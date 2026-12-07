from __future__ import annotations

import sys
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from stt.core.config import Settings
from stt.core.exceptions import ConfigurationError, ModelNotReadyError
from stt.engine.backends.gigaam_backend import GigaAMEngine, GigaAMStream


class Result:
    def __init__(self, text: str) -> None:
        self.text = text
        self.words = [SimpleNamespace(text=text, start=0.0, end=0.1)]


class UpstreamStream:
    def __init__(self) -> None:
        self.reset_count = 0

    def transcribe_partial(self, waveform):
        del waveform
        return {"e2e": Result("Hello "), "raw": Result("hello ")}

    def flush(self):
        return {"e2e": Result("world"), "raw": Result("world")}

    def reset_state(self) -> None:
        self.reset_count += 1


class TorchStub:
    @staticmethod
    def from_numpy(value):
        return value


class ModelStub:
    def __init__(self) -> None:
        self.stream = UpstreamStream()
        self.loaded_args = None

    def create_stream(self, **kwargs):
        self.loaded_args = kwargs
        return self.stream

    def transcribe(self, path, **kwargs):
        assert Path(path).is_file()
        self.loaded_args = kwargs
        return {"e2e": Result("Formatted"), "raw": Result("raw")}

    def transcribe_longform(self, path, **kwargs):
        with wave.open(path) as source:
            assert source.getnframes() > 30 * source.getframerate()
        self.loaded_args = kwargs
        return {
            "e2e": SimpleNamespace(
                text="First. Second.",
                words=[
                    SimpleNamespace(text="First.", start=0.2, end=0.3),
                    SimpleNamespace(text="Second.", start=30.10, end=30.25),
                ],
            ),
            "raw": SimpleNamespace(text="first second"),
        }

    def load_onnx(self, *args, **kwargs):
        self.loaded_args = (args, kwargs)
        return "sessions", "cfg"

    def create_onnx_stream(self, *args, **kwargs):
        self.loaded_args = (args, kwargs)
        return self.stream


def loaded_engine(settings: Settings) -> GigaAMEngine:
    engine = GigaAMEngine(settings)
    engine.model = ModelStub()
    engine._torch = TorchStub()
    engine._loaded = True
    return engine


def test_stream_accumulates_official_incremental_pieces() -> None:
    upstream = UpstreamStream()
    stream = GigaAMStream(upstream, TorchStub(), "ru")
    first = stream.process_audio(np.ones(100, dtype=np.float32))
    final = stream.finalize()
    assert first.text == "Hello "
    assert final.text == "Hello world"
    assert final.raw_text == "hello world"
    assert final.words and final.words[0].end == 0.1
    stream.reset()
    assert upstream.reset_count == 1
    stream.close()


def test_onnx_list_outputs_are_unwrapped() -> None:
    settings = Settings(inference_backend="onnx_cpu")
    engine = loaded_engine(settings)
    engine.model.infer_onnx = lambda *args, **kwargs: {
        "e2e": ["Formatted"],
        "raw": ["raw"],
    }
    engine.model.load_onnx = lambda *args, **kwargs: ("sessions", "cfg")
    result = engine.transcribe_file(np.zeros(160, np.float32), "auto")
    assert result.text == "Formatted"
    assert result.raw_text == "raw"


def test_torch_engine_stream_and_file(tmp_path) -> None:
    settings = Settings(
        inference_backend="pytorch_cpu",
        model_cache_dir=tmp_path,
        model_load_on_startup=False,
    )
    engine = loaded_engine(settings)
    stream = engine.create_stream("uz", 160, timestamps=True)
    assert stream.process_audio(np.ones(10, np.float32)).language == "uz"
    result = engine.transcribe_file(np.zeros(160, np.float32), "ru", timestamps=True)
    assert result.text == "Formatted"
    assert result.raw_text == "raw"
    assert engine.get_health_status()["healthy"] is True
    assert engine.get_model_info().backend == "pytorch_cpu"
    engine.close()
    assert engine.get_health_status()["loaded"] is False


def test_engine_rejects_invalid_context_and_unloaded_model(tmp_path) -> None:
    engine = GigaAMEngine(Settings(inference_backend="pytorch_cpu", model_cache_dir=tmp_path))
    with pytest.raises(ConfigurationError, match="160"):
        engine.create_stream("auto", 100)
    with pytest.raises(ModelNotReadyError):
        engine.create_stream("auto", 160)


def test_torch_file_switches_to_longform_above_thirty_seconds() -> None:
    engine = loaded_engine(Settings(inference_backend="pytorch_cpu"))
    samples = 30 * 16_000
    short = engine.transcribe_file(np.zeros(samples, dtype=np.float32), "ru")
    long = engine.transcribe_file(np.zeros(samples + 1, dtype=np.float32), "auto", timestamps=True)

    assert short.text == "Formatted"
    assert short.words is None
    assert long.text == "First. Second."
    assert long.raw_text == "first second"
    assert long.language is None
    assert long.words and [word.start for word in long.words] == [0.2, 30.10]
    assert engine.model.loaded_args == {
        "language": None,
        "word_timestamps": True,
        "fr_batch_size": 1,
    }


def test_onnx_stream_requires_and_uses_manifest(tmp_path) -> None:
    settings = Settings(
        inference_backend="onnx_cpu",
        model_cache_dir=tmp_path,
        onnx_model_dir=tmp_path / "onnx",
    )
    engine = loaded_engine(settings)
    with pytest.raises(ConfigurationError, match="does not exist"):
        engine.create_stream("auto", 320)
    settings.onnx_model_dir.mkdir()
    with pytest.raises(ConfigurationError, match="manifest"):
        engine.create_stream("auto", 320)
    (settings.onnx_model_dir / "model.streaming.json").write_text("{}")
    assert engine.create_stream("ru", 320)


def test_load_model_rejects_missing_cuda(monkeypatch, tmp_path) -> None:
    torch_stub = SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: False),
    )
    transformers_stub = SimpleNamespace(AutoModel=object())
    monkeypatch.setitem(sys.modules, "torch", torch_stub)
    monkeypatch.setitem(sys.modules, "transformers", transformers_stub)
    settings = Settings(
        device="cuda",
        inference_backend="pytorch_cuda",
        model_precision="fp16",
        model_cache_dir=tmp_path,
    )
    with pytest.raises(ConfigurationError, match="no CUDA"):
        GigaAMEngine(settings).load_model()


def test_metal_model_requires_mps_and_selects_it(monkeypatch) -> None:
    mps = SimpleNamespace(is_available=lambda: False)
    model = SimpleNamespace(eval=lambda: model)

    def load(*args, **kwargs):
        assert kwargs["device"] == "mps"
        assert kwargs["fp16_encoder"] is False
        return model

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(backends=SimpleNamespace(mps=mps)))
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoModel=SimpleNamespace(
                from_pretrained=load,
            )
        ),
    )
    engine = GigaAMEngine(Settings(device="mps", inference_backend="pytorch_mps"))
    with pytest.raises(ConfigurationError, match="MPS is unavailable"):
        engine.load_model()
    assert engine.get_health_status()["loaded"] is False

    mps.is_available = lambda: True
    engine.load_model()
    assert engine.model is model
    assert engine.get_model_info().device == "mps"
