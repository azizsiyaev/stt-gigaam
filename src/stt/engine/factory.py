from __future__ import annotations

from stt.core.config import Settings
from stt.engine.backends.gigaam_backend import GigaAMEngine
from stt.engine.backends.mock_backend import MockEngine
from stt.engine.base import InferenceEngine


def create_engine(settings: Settings) -> InferenceEngine:
    if settings.inference_backend == "mock":
        return MockEngine()
    return GigaAMEngine(settings)
