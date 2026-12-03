from __future__ import annotations

from pydantic import BaseModel


class WordResponse(BaseModel):
    text: str
    start: float
    end: float


class TranscriptionResponse(BaseModel):
    request_id: str
    text: str
    raw_text: str | None
    language: str | None
    audio_duration_seconds: float
    processing_time_ms: float
    real_time_factor: float
    model: str
    backend: str
    words: list[WordResponse] | None = None
