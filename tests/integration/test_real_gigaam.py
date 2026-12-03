from __future__ import annotations

import os
from pathlib import Path

import pytest

from stt.audio.decoder import decode_audio_file
from stt.core.config import Settings
from stt.engine.factory import create_engine

pytestmark = pytest.mark.integration


def _enabled() -> bool:
    return os.getenv("RUN_MODEL_TESTS") == "true"


@pytest.mark.parametrize("language,variable", [("ru", "RU_TEST_AUDIO"), ("uz", "UZ_TEST_AUDIO")])
@pytest.mark.asyncio
async def test_real_file_and_native_stream(language, variable) -> None:
    if not _enabled():
        pytest.skip("set RUN_MODEL_TESTS=true with licensed audio fixtures")
    path = Path(os.environ[variable])
    decoded = await decode_audio_file(path.read_bytes())
    settings = Settings(inference_backend="pytorch_cpu", model_precision="fp32")
    engine = create_engine(settings)
    engine.load_model()
    offline = engine.transcribe_file(decoded.waveform, language)
    assert offline.text.strip()
    stream = engine.create_stream(language, 320)
    pieces = [
        stream.process_audio(decoded.waveform[offset : offset + 3200]).text
        for offset in range(0, decoded.waveform.size, 3200)
    ]
    final = stream.finalize()
    assert final.text.strip() or any(piece.strip() for piece in pieces)
    stream.close()
    engine.close()
