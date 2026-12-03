from __future__ import annotations

from typing import Annotated, cast

from fastapi import Header, Request

from stt.core.config import Settings
from stt.core.security import verify_api_key
from stt.engine.base import InferenceEngine
from stt.services.session_manager import SessionManager
from stt.services.transcription_service import TranscriptionService


def settings_from_request(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def engine_from_request(request: Request) -> InferenceEngine:
    return cast(InferenceEngine, request.app.state.engine)


def sessions_from_request(request: Request) -> SessionManager:
    return cast(SessionManager, request.app.state.sessions)


def transcription_from_request(request: Request) -> TranscriptionService:
    return cast(TranscriptionService, request.app.state.transcription)


def require_api_key(
    request: Request,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    verify_api_key(settings_from_request(request), x_api_key)
