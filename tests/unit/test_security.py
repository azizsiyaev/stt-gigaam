from __future__ import annotations

import pytest

from stt.core.config import Settings
from stt.core.exceptions import AuthenticationError
from stt.core.security import verify_api_key


def test_api_key_comparison() -> None:
    settings = Settings(api_key_enabled=True, api_key="secret", inference_backend="mock")
    verify_api_key(settings, "secret")
    with pytest.raises(AuthenticationError):
        verify_api_key(settings, "wrong")
