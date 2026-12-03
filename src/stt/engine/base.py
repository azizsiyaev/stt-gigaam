from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from stt.audio.types import FloatAudio
from stt.core.config import Language


@dataclass(frozen=True)
class WordTimestamp:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class InferenceResult:
    text: str
    raw_text: str | None = None
    language: str | None = None
    words: list[WordTimestamp] | None = None


@dataclass(frozen=True)
class ModelInfo:
    model_id: str
    revision: str
    backend: str
    device: str
    precision: str
    supported_languages: tuple[str, ...] = ("auto", "ru", "uz")
    supported_future_context_ms: tuple[int, ...] = (160, 320, 640)
    streaming: bool = True
    timestamps: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


class StreamHandle(ABC):
    @abstractmethod
    def process_audio(self, waveform: FloatAudio) -> InferenceResult: ...

    @abstractmethod
    def finalize(self) -> InferenceResult: ...

    @abstractmethod
    def reset(self) -> None: ...

    def close(self) -> None:
        self.reset()


class InferenceEngine(ABC):
    @abstractmethod
    def load_model(self) -> None: ...

    @abstractmethod
    def warmup(self) -> None: ...

    @abstractmethod
    def create_stream(
        self, language: Language, future_context_ms: int, *, timestamps: bool = False
    ) -> StreamHandle: ...

    @abstractmethod
    def transcribe_file(
        self, waveform: FloatAudio, language: Language, *, timestamps: bool = False
    ) -> InferenceResult: ...

    @abstractmethod
    def get_model_info(self) -> ModelInfo: ...

    @abstractmethod
    def get_health_status(self) -> dict[str, object]: ...

    def close(self) -> None:
        return None
