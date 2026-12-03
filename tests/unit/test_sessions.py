from __future__ import annotations

import time

import pytest

from stt.core.config import Settings
from stt.core.exceptions import CapacityError, ProtocolError
from stt.engine.backends.mock_backend import MockEngine
from stt.engine.streaming.session import StreamConfig, StreamingSession
from stt.services.session_manager import SessionManager


@pytest.mark.asyncio
async def test_streaming_session_reset_stop_and_closed_state(tmp_path) -> None:
    settings = Settings(inference_backend="mock", model_cache_dir=tmp_path)
    engine = MockEngine()
    engine.load_model()
    session = StreamingSession(
        "s1",
        StreamConfig(language="ru", enable_vad=False),
        engine.create_stream("ru", 320),
        settings,
        "mock",
    )
    events = await session.process_packet(b"\x00\x00" * 320)
    assert events[0]["type"] == "transcript.partial"
    assert events[0]["revision"] == 1
    reset = await session.reset()
    assert reset[0]["type"] == "session.reset"
    stopped = await session.stop()
    assert stopped[-1]["type"] == "session.completed"
    with pytest.raises(ProtocolError, match="closed"):
        await session.process_packet(b"\x00\x00")


@pytest.mark.asyncio
async def test_stream_duration_limit(tmp_path) -> None:
    settings = Settings(
        inference_backend="mock",
        model_cache_dir=tmp_path,
        max_stream_duration_seconds=1,
    )
    engine = MockEngine()
    engine.load_model()
    session = StreamingSession(
        "s1", StreamConfig(), engine.create_stream("auto", 320), settings, "mock"
    )
    session.created_at = time.monotonic() - 2
    with pytest.raises(ProtocolError, match="duration"):
        await session.process_packet(b"\x00\x00")


@pytest.mark.asyncio
async def test_manager_capacity_and_cleanup(tmp_path) -> None:
    settings = Settings(
        inference_backend="mock",
        model_cache_dir=tmp_path,
        max_concurrent_streams=1,
        stream_idle_timeout_seconds=5,
    )
    engine = MockEngine()
    engine.load_model()
    manager = SessionManager(engine, settings)
    await manager.start()
    session = await manager.create(StreamConfig())
    assert manager.active_count == 1
    with pytest.raises(CapacityError):
        await manager.create(StreamConfig())
    await manager.remove(session.session_id)
    assert manager.active_count == 0
    await manager.close()
