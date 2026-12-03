from __future__ import annotations

from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from stt.api.schemas.websocket import ControlMessage, StartMessage
from stt.audio.validation import validate_stream_format
from stt.core.exceptions import AuthenticationError, STTError
from stt.core.security import verify_api_key
from stt.engine.streaming.session import StreamConfig
from stt.observability.metrics import STREAM_ERRORS


async def audio_stream(websocket: WebSocket) -> None:
    settings = websocket.app.state.settings
    supplied_key = websocket.headers.get("x-api-key") or websocket.query_params.get("api_key")
    try:
        verify_api_key(settings, supplied_key)
    except AuthenticationError:
        await websocket.close(code=4401, reason="authentication required")
        return
    await websocket.accept()
    session = None
    try:
        initial = await websocket.receive_json()
        start = StartMessage.model_validate(initial)
        validate_stream_format(
            start.config.sample_rate, start.config.channels, start.config.encoding
        )
        config = StreamConfig(**start.config.model_dump())
        session = await websocket.app.state.sessions.create(config)
        info = websocket.app.state.engine.get_model_info()
        await websocket.send_json(
            {
                "type": "session.started",
                "session_id": session.session_id,
                "model": info.model_id,
                "backend": info.backend,
                "partial_semantics": "replacement",
            }
        )
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if message.get("bytes") is not None:
                for event in await session.process_packet(message["bytes"]):
                    await websocket.send_json(event)
                continue
            text = message.get("text")
            if text is None:
                continue
            control = ControlMessage.model_validate_json(text)
            if control.type == "ping":
                await websocket.send_json({"type": "pong", "session_id": session.session_id})
            elif control.type == "reset":
                for event in await session.reset():
                    await websocket.send_json(event)
            elif control.type == "stop":
                for event in await session.stop():
                    await websocket.send_json(event)
                await websocket.close(code=1000)
                break
    except WebSocketDisconnect:
        pass
    except (ValidationError, ValueError, STTError) as exc:
        code = exc.code if isinstance(exc, STTError) else "invalid_message"
        STREAM_ERRORS.labels(code=code).inc()
        await _safe_error(websocket, code, str(exc))
    except Exception as exc:  # pragma: no cover - protective protocol boundary
        STREAM_ERRORS.labels(code="internal_error").inc()
        await _safe_error(websocket, "internal_error", "stream processing failed")
        websocket.app.state.logger.exception("websocket_failed", error=str(exc))
    finally:
        if session is not None:
            await websocket.app.state.sessions.remove(session.session_id)


async def _safe_error(websocket: WebSocket, code: str, message: str) -> None:
    try:
        payload: dict[str, Any] = {
            "type": "session.error",
            "error": {"code": code, "message": message},
        }
        await websocket.send_json(payload)
        await websocket.close(code=4400)
    except RuntimeError:
        pass
