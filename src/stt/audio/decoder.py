from __future__ import annotations

import asyncio
import os
import tempfile
from contextlib import suppress
from dataclasses import dataclass

import numpy as np

from stt.audio.types import FloatAudio
from stt.core.exceptions import InvalidAudioError


@dataclass(frozen=True)
class DecodedAudio:
    waveform: FloatAudio
    sample_rate: int = 16_000

    @property
    def duration_seconds(self) -> float:
        return self.waveform.size / self.sample_rate


async def decode_audio_file(data: bytes, *, timeout_seconds: float = 60.0) -> DecodedAudio:
    """Decode untrusted media through FFmpeg without invoking a shell."""
    fd, path = tempfile.mkstemp(prefix="stt-upload-", suffix=".audio")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            path,
            "-map_metadata",
            "-1",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "pipe:1",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout_seconds)
        except TimeoutError:
            process.kill()
            await process.wait()
            raise InvalidAudioError("audio decoding timed out") from None
        if process.returncode != 0 or not stdout:
            message = stderr.decode("utf-8", errors="replace")[-500:]
            raise InvalidAudioError(
                "FFmpeg could not decode the audio", details={"ffmpeg": message}
            )
        return DecodedAudio(np.frombuffer(stdout, dtype="<f4").copy())
    except FileNotFoundError as exc:
        raise InvalidAudioError("FFmpeg is not installed") from exc
    finally:
        with suppress(FileNotFoundError):
            os.unlink(path)
