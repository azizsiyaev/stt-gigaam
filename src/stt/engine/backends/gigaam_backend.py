from __future__ import annotations

import tempfile
import threading
import wave
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np

from stt.audio.types import FloatAudio
from stt.core.config import DeviceName, Language, Settings
from stt.core.exceptions import ConfigurationError, ModelNotReadyError
from stt.engine.base import InferenceEngine, InferenceResult, ModelInfo, StreamHandle, WordTimestamp

GIGAAM_SHORTFORM_MAX_SAMPLES = 30 * 16_000  # Pinned model's limit for 16 kHz input.


def _head(result: Any, name: str) -> Any:
    if isinstance(result, dict):
        return result.get(name)
    return result


def _text(result: Any) -> str:
    value = getattr(result, "text", result or "")
    if isinstance(value, list | tuple):
        value = value[0] if value else ""
    return str(value)


def _convert_words(result: Any) -> list[WordTimestamp] | None:
    words = getattr(result, "words", None)
    if words is None:
        return None
    return [WordTimestamp(str(word.text), float(word.start), float(word.end)) for word in words]


class GigaAMStream(StreamHandle):
    """Adapts upstream incremental pieces to application-level accumulated hypotheses."""

    def __init__(self, stream: Any, torch_module: Any, language: Language) -> None:
        self._stream = stream
        self._torch = torch_module
        self._language = None if language == "auto" else language
        self._formatted = ""
        self._raw = ""
        self._lock = threading.Lock()

    def _result(self, upstream: Any) -> InferenceResult:
        formatted = _head(upstream, "e2e")
        raw = _head(upstream, "raw")
        if formatted is None:
            formatted = raw
        if raw is None:
            raw = formatted
        self._formatted += _text(formatted)
        self._raw += _text(raw)
        return InferenceResult(
            text=self._formatted,
            raw_text=self._raw,
            language=self._language,
            words=_convert_words(formatted),
        )

    def process_audio(self, waveform: FloatAudio) -> InferenceResult:
        with self._lock:
            tensor = self._torch.from_numpy(np.asarray(waveform, dtype=np.float32))
            return self._result(self._stream.transcribe_partial(tensor))

    def finalize(self) -> InferenceResult:
        with self._lock:
            return self._result(self._stream.flush())

    def reset(self) -> None:
        with self._lock:
            self._stream.reset_state()
            self._formatted = ""
            self._raw = ""


class GigaAMEngine(InferenceEngine):
    """Official Transformers remote-code adapter pinned to an immutable model revision."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model: Any | None = None
        self._torch: Any | None = None
        self._loaded = False

    @property
    def is_onnx(self) -> bool:
        return self.settings.inference_backend.startswith("onnx")

    @property
    def device(self) -> DeviceName:
        if self.settings.inference_backend.endswith("cuda"):
            return "cuda"
        if self.settings.inference_backend == "pytorch_mps":
            return "mps"
        return "cpu"

    def load_model(self) -> None:
        try:
            torch = import_module("torch")
            auto_model = import_module("transformers").AutoModel
        except ImportError as exc:  # pragma: no cover - exercised in deployment images
            raise ConfigurationError(
                "GigaAM dependencies are not installed; install the torch or ONNX service extra"
            ) from exc

        device = self.device
        if device == "mps" and not torch.backends.mps.is_available():
            raise ConfigurationError(
                "Metal was requested but PyTorch MPS is unavailable; "
                "run the server natively on a supported Mac"
            )
        if device == "cuda" and not torch.cuda.is_available():
            if not self.settings.allow_cpu_fallback:
                raise ConfigurationError(
                    "CUDA was explicitly requested but no CUDA device is available"
                )
            raise ConfigurationError(
                "CPU fallback requires an explicitly selected CPU backend; "
                "refusing a silent backend change"
            )
        self.model = auto_model.from_pretrained(
            self.settings.model_id,
            revision=self.settings.model_revision,
            trust_remote_code=True,
            cache_dir=str(self.settings.model_cache_dir),
            device=device,
            language=self.settings.default_language,
            fp16_encoder=self.settings.model_precision == "fp16",
        ).eval()
        self._torch = torch
        self._loaded = True

    def warmup(self) -> None:
        if not self._loaded:
            self.load_model()
        assert self._torch is not None
        stream = self.create_stream(self.settings.default_language, self.settings.future_context_ms)
        stream.process_audio(np.zeros(3_200, dtype=np.float32))
        stream.finalize()
        stream.close()

    def _require_model(self) -> Any:
        if not self._loaded or self.model is None:
            raise ModelNotReadyError("model has not been loaded")
        return self.model

    def _create_torch_stream(
        self, language: Language, future_context_ms: int, timestamps: bool
    ) -> Any:
        model = self._require_model()
        selected = None if language == "auto" else language
        try:
            return model.create_stream(
                future_context_ms=future_context_ms,
                language=selected,
                word_timestamps=timestamps,
            )
        except TypeError:
            stream = model.create_stream(future_context_ms=future_context_ms)
            if selected is not None and hasattr(stream, "set_language"):
                stream.set_language(selected)
            return stream

    def _create_onnx_stream(self, language: Language, future_context_ms: int) -> Any:
        model = self._require_model()
        directory = self.settings.onnx_model_dir
        if not directory.exists():
            raise ConfigurationError(
                f"ONNX artifact directory does not exist: {directory}; "
                "run scripts/export_onnx.py first"
            )
        manifests = sorted(directory.glob("*.streaming.json"))
        if not manifests:
            raise ConfigurationError(f"no streaming ONNX manifest found in {directory}")
        prefix = manifests[0].name.removesuffix(".streaming.json")
        provider = (
            "CUDAExecutionProvider"
            if self.settings.inference_backend.endswith("cuda")
            else "CPUExecutionProvider"
        )
        sessions, cfg = model.load_onnx(
            str(directory),
            prefix,
            provider=provider,
            streaming=True,
            num_threads=self.settings.cpu_intra_op_threads,
        )
        return model.create_onnx_stream(
            cfg,
            sessions,
            future_context_ms=future_context_ms,
            language=None if language == "auto" else language,
        )

    def create_stream(
        self, language: Language, future_context_ms: int, *, timestamps: bool = False
    ) -> StreamHandle:
        if future_context_ms not in (160, 320, 640):
            raise ConfigurationError("GigaAM supports only 160, 320, or 640 ms future context")
        upstream = (
            self._create_onnx_stream(language, future_context_ms)
            if self.is_onnx
            else self._create_torch_stream(language, future_context_ms, timestamps)
        )
        return GigaAMStream(upstream, self._torch, language)

    def transcribe_file(
        self, waveform: FloatAudio, language: Language, *, timestamps: bool = False
    ) -> InferenceResult:
        model = self._require_model()
        pcm = np.clip(np.asarray(waveform, dtype=np.float32), -1, 1)
        with tempfile.TemporaryDirectory(prefix="stt-infer-") as directory:
            path = Path(directory) / "audio.wav"
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(16_000)
                output.writeframes((pcm * 32767).astype("<i2").tobytes())
            selected = None if language == "auto" else language
            if self.is_onnx:
                sessions, cfg = model.load_onnx(
                    str(self.settings.onnx_model_dir),
                    None,
                    provider=(
                        "CUDAExecutionProvider"
                        if self.settings.inference_backend.endswith("cuda")
                        else "CPUExecutionProvider"
                    ),
                    num_threads=self.settings.cpu_intra_op_threads,
                )
                result = model.infer_onnx(str(path), cfg, sessions, language=selected)
            elif pcm.size > GIGAAM_SHORTFORM_MAX_SAMPLES:
                # Decode one VAD segment at a time to bound the ASR batch on long files.
                result = model.transcribe_longform(
                    str(path), language=selected, word_timestamps=timestamps, fr_batch_size=1
                )
            else:
                result = model.transcribe(str(path), language=selected, word_timestamps=timestamps)
        formatted = _head(result, "e2e")
        raw = _head(result, "raw")
        if formatted is None:
            formatted = raw
        if raw is None:
            raw = formatted
        return InferenceResult(
            text=_text(formatted),
            raw_text=_text(raw),
            language=selected,
            words=_convert_words(formatted) if timestamps else None,
        )

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            model_id=self.settings.model_id,
            revision=self.settings.model_revision,
            backend=self.settings.inference_backend,
            device=self.device,
            precision=self.settings.model_precision,
            timestamps=not self.is_onnx,
            extra={"upstream_revision": "e9bbf2e773eedd217c6f0d3b89b9728c41332b7d"},
        )

    def get_health_status(self) -> dict[str, object]:
        return {
            "loaded": self._loaded,
            "healthy": self._loaded,
            "backend": self.settings.inference_backend,
        }

    def close(self) -> None:
        self.model = None
        self._loaded = False
