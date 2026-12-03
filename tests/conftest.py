from __future__ import annotations

import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from stt.api.app import create_app
from stt.core.config import Settings
from stt.engine.backends.mock_backend import MockEngine


@pytest.fixture
def settings(tmp_path):
    return Settings(
        inference_backend="mock",
        model_cache_dir=tmp_path,
        model_load_on_startup=True,
        json_logs=False,
        stream_idle_timeout_seconds=5,
    )


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings, MockEngine())) as test_client:
        yield test_client


@pytest.fixture
def wav_bytes() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16_000)
        signal = (np.sin(np.arange(3_200) * 0.1) * 5_000).astype("<i2")
        wav.writeframes(signal.tobytes())
    return output.getvalue()
