from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import PlainTextResponse

from stt.api.dependencies import require_api_key
from stt.api.schemas.transcription import TranscriptionResponse, WordResponse
from stt.audio.decoder import decode_audio_file
from stt.audio.validation import validate_upload
from stt.core.config import Language
from stt.core.exceptions import InvalidAudioError

router = APIRouter(prefix="/v1/audio", tags=["transcription"])


@router.post(
    "/transcriptions",
    dependencies=[Depends(require_api_key)],
    response_model=None,
)
async def transcribe(
    request: Request,
    file: Annotated[UploadFile, File()],
    language: Annotated[Language, Form()] = "auto",
    response_format: Annotated[Literal["json", "text", "verbose_json"], Form()] = "json",
    timestamps: Annotated[bool, Form()] = False,
    normalize_text: Annotated[bool, Form()] = False,
) -> TranscriptionResponse | PlainTextResponse:
    del (
        normalize_text
    )  # Raw model output remains available; deterministic normalization is opt-in roadmap work.
    settings = request.app.state.settings
    limit = settings.max_upload_size_mb * 1024 * 1024
    chunks: list[bytes] = []
    size = 0
    while chunk := await file.read(1024 * 1024):
        size += len(chunk)
        if size > limit:
            raise InvalidAudioError("audio file exceeds the configured size limit")
        chunks.append(chunk)
    data = b"".join(chunks)
    validate_upload(data, limit)
    decoded = await decode_audio_file(data)
    result, elapsed = await request.app.state.transcription.transcribe(
        decoded.waveform, language, timestamps=timestamps
    )
    if response_format == "text":
        return PlainTextResponse(result.text)
    info = request.app.state.engine.get_model_info()
    words = [WordResponse(**word.__dict__) for word in result.words] if result.words else None
    return TranscriptionResponse(
        request_id=f"req_{uuid.uuid4().hex}",
        text=result.text,
        raw_text=result.raw_text,
        language=result.language,
        audio_duration_seconds=decoded.duration_seconds,
        processing_time_ms=elapsed * 1000,
        real_time_factor=elapsed / decoded.duration_seconds if decoded.duration_seconds else 0,
        model=info.model_id,
        backend=info.backend,
        words=words,
    )
