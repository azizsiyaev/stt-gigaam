from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Language = Literal["auto", "ru", "uz"]
DeviceName = Literal["cpu", "cuda", "mps"]
BackendName = Literal["mock", "pytorch_cpu", "pytorch_cuda", "pytorch_mps", "onnx_cpu", "onnx_cuda"]
Precision = Literal["fp32", "fp16", "int8"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    app_name: str = "multilingual-stt"
    app_version: str = "0.1.0"
    host: str = "0.0.0.0"  # noqa: S104 - container service must listen on all interfaces
    port: int = Field(8010, ge=1, le=65535)
    log_level: str = "INFO"
    json_logs: bool = True

    model_id: str = "ai-sage/GigaAM-Multilingual-v2"
    model_revision: str = "c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8"
    model_cache_dir: Path = Path("models")
    model_load_on_startup: bool = True
    device: DeviceName = "cpu"
    inference_backend: BackendName = "pytorch_cpu"
    model_precision: Precision = "fp32"
    allow_cpu_fallback: bool = False
    onnx_model_dir: Path = Path("models/onnx")
    cpu_intra_op_threads: int = Field(4, ge=1)
    cpu_inter_op_threads: int = Field(1, ge=1)

    default_language: Language = "auto"
    future_context_ms: Literal[160, 320, 640] = 320
    max_concurrent_streams: int = Field(10, ge=1)
    max_pending_requests: int = Field(20, ge=0)
    stream_idle_timeout_seconds: int = Field(60, ge=5)
    max_stream_duration_seconds: int = Field(3600, ge=1)

    vad_enabled: bool = True
    vad_threshold: float = Field(0.015, gt=0, lt=1)
    min_speech_duration_ms: int = Field(200, ge=0)
    min_silence_duration_ms: int = Field(500, ge=0)
    speech_pre_roll_ms: int = Field(200, ge=0)

    max_upload_size_mb: int = Field(100, ge=1)
    max_audio_duration_seconds: int = Field(3600, ge=1)
    api_key_enabled: bool = False
    api_key: str | None = None
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:8091"]
    trusted_hosts: list[str] = ["*"]
    metrics_enabled: bool = True

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        value = value.upper()
        if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("unsupported log level")
        return value

    @field_validator("future_context_ms", mode="before")
    @classmethod
    def parse_future_context_ms(cls, value: object) -> object:
        """Allow the integer-valued setting to be supplied through string-only env files."""
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                return value
        return value

    @model_validator(mode="after")
    def validate_combination(self) -> Settings:
        if self.api_key_enabled and not self.api_key:
            raise ValueError("API_KEY must be set when API_KEY_ENABLED=true")
        wants_cuda = self.device == "cuda" or self.inference_backend.endswith("cuda")
        if wants_cuda and self.inference_backend.endswith("cpu"):
            raise ValueError("CUDA device cannot use a CPU-only backend")
        if self.device == "mps" and self.inference_backend != "pytorch_mps":
            raise ValueError("Metal requires INFERENCE_BACKEND=pytorch_mps")
        if self.inference_backend == "pytorch_mps" and self.device == "cuda":
            raise ValueError("The PyTorch Metal backend requires an MPS device")
        if self.model_precision == "fp16" and self.inference_backend.endswith("cpu"):
            raise ValueError("FP16 is not supported by the configured CPU backend")
        if self.model_precision == "int8" and not self.inference_backend.startswith("onnx"):
            raise ValueError("INT8 requires an ONNX backend")
        if self.inference_backend == "pytorch_mps" and self.model_precision != "fp32":
            raise ValueError("The PyTorch Metal backend requires FP32")
        return self

    @classmethod
    def from_yaml(cls, *paths: Path, **overrides: object) -> Settings:
        values: dict[str, object] = {}
        for path in paths:
            with path.open(encoding="utf-8") as stream:
                loaded = yaml.safe_load(stream) or {}
            if not isinstance(loaded, dict):
                raise ValueError(f"configuration profile must be a mapping: {path}")
            values.update(loaded)
        values.update(overrides)
        return cls.model_validate(values)


@lru_cache
def get_settings() -> Settings:
    return Settings()
