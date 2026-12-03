from __future__ import annotations

from stt.audio.types import FloatAudio
from stt.core.config import Language
from stt.engine.base import InferenceEngine, InferenceResult, ModelInfo, StreamHandle


class MockStream(StreamHandle):
    def __init__(self, language: Language) -> None:
        self.language = "ru" if language == "auto" else language
        self._chunks = 0

    def process_audio(self, waveform: FloatAudio) -> InferenceResult:
        if waveform.size:
            self._chunks += 1
        text = "тест" if self.language == "ru" else "sinov"
        return InferenceResult(
            text=text if self._chunks else "", raw_text=text, language=self.language
        )

    def finalize(self) -> InferenceResult:
        text = "тест завершён" if self.language == "ru" else "sinov tugadi"
        return InferenceResult(text=text, raw_text=text.lower(), language=self.language)

    def reset(self) -> None:
        self._chunks = 0


class MockEngine(InferenceEngine):
    def __init__(self) -> None:
        self.loaded = False

    def load_model(self) -> None:
        self.loaded = True

    def warmup(self) -> None:
        if not self.loaded:
            self.load_model()

    def create_stream(
        self, language: Language, future_context_ms: int, *, timestamps: bool = False
    ) -> StreamHandle:
        del future_context_ms, timestamps
        return MockStream(language)

    def transcribe_file(
        self, waveform: FloatAudio, language: Language, *, timestamps: bool = False
    ) -> InferenceResult:
        del waveform, timestamps
        selected = "ru" if language == "auto" else language
        text = "тестовая расшифровка" if selected == "ru" else "sinov transkripsiyasi"
        return InferenceResult(text=text, raw_text=text, language=selected)

    def get_model_info(self) -> ModelInfo:
        return ModelInfo("mock", "test", "mock", "cpu", "fp32")

    def get_health_status(self) -> dict[str, object]:
        return {"loaded": self.loaded, "healthy": self.loaded}
