from __future__ import annotations

import asyncio
import time

from stt.audio.types import FloatAudio
from stt.core.config import Language
from stt.core.exceptions import InvalidAudioError
from stt.engine.base import InferenceEngine, InferenceResult
from stt.observability.metrics import (
    AUDIO_SECONDS,
    FILE_DURATION,
    FILE_REQUESTS,
    INFERENCE_DURATION,
)


class TranscriptionService:
    def __init__(self, engine: InferenceEngine, max_duration_seconds: int) -> None:
        self.engine = engine
        self.max_duration_seconds = max_duration_seconds
        self._offline_lock = asyncio.Semaphore(1)

    async def transcribe(
        self, waveform: FloatAudio, language: Language, *, timestamps: bool = False
    ) -> tuple[InferenceResult, float]:
        duration = waveform.size / 16_000
        if duration > self.max_duration_seconds:
            raise InvalidAudioError(
                "audio duration exceeds the configured limit",
                details={"duration_seconds": duration, "limit_seconds": self.max_duration_seconds},
            )
        started = time.monotonic()
        try:
            async with self._offline_lock:
                result = await asyncio.to_thread(
                    self.engine.transcribe_file, waveform, language, timestamps=timestamps
                )
            elapsed = time.monotonic() - started
            FILE_REQUESTS.labels(status="success").inc()
            FILE_DURATION.observe(elapsed)
            AUDIO_SECONDS.labels(mode="file").inc(duration)
            INFERENCE_DURATION.labels(
                mode="file", backend=self.engine.get_model_info().backend
            ).observe(elapsed)
            return result, elapsed
        except Exception:
            FILE_REQUESTS.labels(status="error").inc()
            raise
