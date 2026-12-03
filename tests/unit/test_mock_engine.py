from __future__ import annotations

import numpy as np

from stt.engine.backends.mock_backend import MockEngine


def test_mock_engine_stream_lifecycle() -> None:
    engine = MockEngine()
    engine.load_model()
    stream = engine.create_stream("uz", 320)
    assert stream.process_audio(np.ones(160, np.float32)).text == "sinov"
    assert stream.finalize().text == "sinov tugadi"
    stream.reset()
    assert stream.process_audio(np.empty(0, np.float32)).text == ""
