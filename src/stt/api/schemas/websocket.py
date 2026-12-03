from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from stt.core.config import Language


class StartConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language = "auto"
    sample_rate: int = 16_000
    encoding: Literal["pcm_s16le"] = "pcm_s16le"
    channels: Literal[1] = 1
    enable_partial_results: bool = True
    enable_vad: bool = True
    future_context_ms: Literal[160, 320, 640] = 320


class StartMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["start"]
    config: StartConfig = Field(default_factory=StartConfig)


class ControlMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["stop", "reset", "ping"]
