from __future__ import annotations

from stt.core.exceptions import InvalidAudioError

SUPPORTED_SAMPLE_RATES = {8_000, 16_000, 24_000, 44_100, 48_000}
SUPPORTED_STREAM_ENCODINGS = {"pcm_s16le"}


def validate_stream_format(sample_rate: int, channels: int, encoding: str) -> None:
    if sample_rate not in SUPPORTED_SAMPLE_RATES:
        raise InvalidAudioError(
            f"unsupported sample rate: {sample_rate}",
            details={"supported_sample_rates": sorted(SUPPORTED_SAMPLE_RATES)},
        )
    if channels != 1:
        raise InvalidAudioError("streaming audio must be mono")
    if encoding not in SUPPORTED_STREAM_ENCODINGS:
        raise InvalidAudioError(
            f"unsupported streaming encoding: {encoding}",
            details={"supported_encodings": sorted(SUPPORTED_STREAM_ENCODINGS)},
        )


def validate_upload(data: bytes, max_size_bytes: int) -> None:
    if not data:
        raise InvalidAudioError("audio file is empty")
    if len(data) > max_size_bytes:
        raise InvalidAudioError(
            "audio file exceeds the configured size limit",
            details={"max_size_bytes": max_size_bytes},
        )
