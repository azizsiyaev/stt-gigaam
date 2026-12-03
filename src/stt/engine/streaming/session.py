from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any

from stt.audio.buffer import PCM16Buffer
from stt.audio.resampler import StreamingLinearResampler
from stt.audio.vad import EnergyVAD, VADEvent
from stt.core.config import Language, Settings
from stt.core.exceptions import ProtocolError
from stt.engine.base import StreamHandle
from stt.observability.metrics import AUDIO_SECONDS, FINALIZATION, FIRST_PARTIAL, INFERENCE_DURATION


@dataclass(frozen=True)
class StreamConfig:
    language: Language = "auto"
    sample_rate: int = 16_000
    encoding: str = "pcm_s16le"
    channels: int = 1
    enable_partial_results: bool = True
    enable_vad: bool = True
    future_context_ms: int = 320


@dataclass
class StreamingSession:
    session_id: str
    config: StreamConfig
    stream: StreamHandle
    settings: Settings
    backend: str
    created_at: float = field(default_factory=time.monotonic)
    last_activity: float = field(default_factory=time.monotonic)
    segment_id: int = 1
    revision: int = 0
    closed: bool = False
    _pcm: PCM16Buffer = field(default_factory=PCM16Buffer)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _first_partial: bool = False

    def __post_init__(self) -> None:
        self._resampler = StreamingLinearResampler(self.config.sample_rate)
        self._vad = EnergyVAD(
            threshold=self.settings.vad_threshold,
            min_speech_ms=self.settings.min_speech_duration_ms,
            min_silence_ms=self.settings.min_silence_duration_ms,
        )

    async def process_packet(self, packet: bytes) -> list[dict[str, Any]]:
        async with self._lock:
            self._ensure_open()
            self.last_activity = time.monotonic()
            if self.last_activity - self.created_at > self.settings.max_stream_duration_seconds:
                raise ProtocolError("maximum stream duration exceeded")
            audio = self._resampler.process(self._pcm.push(packet))
            if audio.size == 0:
                return []
            AUDIO_SECONDS.labels(mode="stream").inc(audio.size / 16_000)
            events: list[dict[str, Any]] = []
            vad_event = (
                self._vad.process(audio)
                if self.config.enable_vad and self.settings.vad_enabled
                else VADEvent.NONE
            )
            if vad_event is VADEvent.SPEECH_STARTED:
                events.append(self._event("speech.started"))
            started = time.monotonic()
            result = await asyncio.to_thread(self.stream.process_audio, audio)
            INFERENCE_DURATION.labels(mode="stream", backend=self.backend).observe(
                time.monotonic() - started
            )
            if self.config.enable_partial_results and result.text:
                self.revision += 1
                if not self._first_partial:
                    FIRST_PARTIAL.observe(time.monotonic() - self.created_at)
                    self._first_partial = True
                events.append(
                    self._event(
                        "transcript.partial",
                        revision=self.revision,
                        text=result.text,
                        raw_text=result.raw_text,
                        language=result.language or self.config.language,
                    )
                )
            if vad_event is VADEvent.SPEECH_ENDED:
                events.append(self._event("speech.ended"))
                events.extend(await self._finalize_segment(reset=True))
            return events

    async def stop(self) -> list[dict[str, Any]]:
        async with self._lock:
            self._ensure_open()
            self._pcm.finalize()
            events = await self._finalize_segment(reset=False)
            self.closed = True
            await asyncio.to_thread(self.stream.close)
            events.append(self._event("session.completed"))
            return events

    async def reset(self) -> list[dict[str, Any]]:
        async with self._lock:
            self._ensure_open()
            await asyncio.to_thread(self.stream.reset)
            self._pcm.reset()
            self._resampler.reset()
            self._vad.reset()
            self.segment_id += 1
            self.revision = 0
            return [self._event("session.reset")]

    async def close(self) -> None:
        async with self._lock:
            if not self.closed:
                self.closed = True
                await asyncio.to_thread(self.stream.close)

    async def _finalize_segment(self, *, reset: bool) -> list[dict[str, Any]]:
        started = time.monotonic()
        result = await asyncio.to_thread(self.stream.finalize)
        FINALIZATION.observe(time.monotonic() - started)
        events: list[dict[str, Any]] = []
        if result.text or result.raw_text:
            events.append(
                self._event(
                    "transcript.final",
                    text=result.text,
                    raw_text=result.raw_text,
                    language=result.language or self.config.language,
                    is_final=True,
                    words=[word.__dict__ for word in result.words] if result.words else None,
                )
            )
        if reset:
            await asyncio.to_thread(self.stream.reset)
            self.segment_id += 1
            self.revision = 0
        return events

    def _event(self, event_type: str, **values: Any) -> dict[str, Any]:
        return {
            "type": event_type,
            "session_id": self.session_id,
            "segment_id": self.segment_id,
            **{key: value for key, value in values.items() if value is not None},
        }

    def _ensure_open(self) -> None:
        if self.closed:
            raise ProtocolError("session is already closed")
