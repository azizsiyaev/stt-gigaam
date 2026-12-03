from __future__ import annotations

import asyncio
import time
import uuid

from stt.core.config import Settings
from stt.core.exceptions import CapacityError
from stt.engine.base import InferenceEngine
from stt.engine.streaming.session import StreamConfig, StreamingSession
from stt.observability.metrics import ACTIVE_STREAMS, REJECTED_SESSIONS, STREAMS_TOTAL


class SessionManager:
    def __init__(self, engine: InferenceEngine, settings: Settings) -> None:
        self.engine = engine
        self.settings = settings
        self._sessions: dict[str, StreamingSession] = {}
        self._lock = asyncio.Lock()
        self._cleanup_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        self._cleanup_task = asyncio.create_task(self._cleanup_loop(), name="session-cleanup")

    async def create(self, config: StreamConfig) -> StreamingSession:
        async with self._lock:
            if len(self._sessions) >= self.settings.max_concurrent_streams:
                REJECTED_SESSIONS.labels(reason="capacity").inc()
                raise CapacityError("maximum concurrent stream capacity reached")
            session_id = f"session_{uuid.uuid4().hex}"
            stream = await asyncio.to_thread(
                self.engine.create_stream,
                config.language,
                config.future_context_ms,
            )
            session = StreamingSession(
                session_id,
                config,
                stream,
                self.settings,
                self.engine.get_model_info().backend,
            )
            self._sessions[session_id] = session
            ACTIVE_STREAMS.inc()
            STREAMS_TOTAL.inc()
            return session

    async def remove(self, session_id: str) -> None:
        async with self._lock:
            session = self._sessions.pop(session_id, None)
            if session is not None:
                ACTIVE_STREAMS.dec()
        if session is not None:
            await session.close()

    async def close(self) -> None:
        if self._cleanup_task:
            self._cleanup_task.cancel()
            await asyncio.gather(self._cleanup_task, return_exceptions=True)
        async with self._lock:
            sessions = list(self._sessions.values())
            self._sessions.clear()
            if sessions:
                ACTIVE_STREAMS.dec(len(sessions))
        await asyncio.gather(*(session.close() for session in sessions), return_exceptions=True)

    @property
    def active_count(self) -> int:
        return len(self._sessions)

    async def _cleanup_loop(self) -> None:
        while True:
            await asyncio.sleep(min(5, self.settings.stream_idle_timeout_seconds / 2))
            cutoff = time.monotonic() - self.settings.stream_idle_timeout_seconds
            async with self._lock:
                stale = [
                    sid for sid, session in self._sessions.items() if session.last_activity < cutoff
                ]
            for session_id in stale:
                await self.remove(session_id)
