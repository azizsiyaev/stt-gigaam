from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from stt.api.routes import health, info, transcriptions
from stt.api.websocket import audio_stream
from stt.core.config import Settings, get_settings
from stt.core.exceptions import STTError
from stt.core.logging import configure_logging
from stt.engine.base import InferenceEngine
from stt.engine.factory import create_engine
from stt.observability.metrics import MODEL_LOADED
from stt.services.session_manager import SessionManager
from stt.services.transcription_service import TranscriptionService


def create_app(settings: Settings | None = None, engine: InferenceEngine | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_logs=settings.json_logs)
    logger = structlog.get_logger("stt")
    engine = engine or create_engine(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.engine = engine
        app.state.logger = logger
        app.state.sessions = SessionManager(engine, settings)
        app.state.transcription = TranscriptionService(engine, settings.max_audio_duration_seconds)
        if settings.model_load_on_startup:
            await asyncio.to_thread(engine.load_model)
            await asyncio.to_thread(engine.warmup)
        MODEL_LOADED.set(1 if engine.get_health_status().get("loaded") else 0)
        await app.state.sessions.start()
        try:
            yield
        finally:
            await app.state.sessions.close()
            await asyncio.to_thread(engine.close)
            MODEL_LOADED.set(0)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
    app.include_router(health.router)
    app.include_router(info.router)
    app.include_router(transcriptions.router)

    @app.websocket("/v1/audio/stream")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await audio_stream(websocket)

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        if not settings.metrics_enabled:
            return Response(status_code=404)
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.exception_handler(STTError)
    async def stt_error_handler(request: Request, exc: STTError) -> JSONResponse:
        request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex}"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "request_id": request_id,
                    "details": exc.details,
                }
            },
        )

    return app
