from __future__ import annotations

import pytest
from pydantic import ValidationError

from stt.core.config import Settings


def test_defaults_are_production_bounded() -> None:
    settings = Settings()
    assert settings.max_concurrent_streams == 10
    assert settings.future_context_ms in (160, 320, 640)
    assert settings.allow_cpu_fallback is False


def test_integer_literal_is_loaded_from_env_file(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("FUTURE_CONTEXT_MS=640\n", encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert settings.future_context_ms == 640


def test_api_key_requires_secret() -> None:
    with pytest.raises(ValidationError, match="API_KEY"):
        Settings(api_key_enabled=True)


def test_cpu_rejects_fp16() -> None:
    with pytest.raises(ValidationError, match="FP16"):
        Settings(inference_backend="pytorch_cpu", model_precision="fp16")


def test_metal_precision_and_backend_validation() -> None:
    with pytest.raises(ValidationError, match="FP32"):
        Settings(device="mps", inference_backend="pytorch_mps", model_precision="fp16")
    with pytest.raises(ValidationError, match="pytorch_mps"):
        Settings(device="mps", inference_backend="pytorch_cpu")


def test_yaml_profiles_merge(tmp_path) -> None:
    base = tmp_path / "base.yaml"
    profile = tmp_path / "profile.yaml"
    base.write_text("max_concurrent_streams: 7\nfuture_context_ms: 160\n")
    profile.write_text("max_concurrent_streams: 11\n")
    settings = Settings.from_yaml(base, profile, inference_backend="mock")
    assert settings.max_concurrent_streams == 11
    assert settings.future_context_ms == 160
