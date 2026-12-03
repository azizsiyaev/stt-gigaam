from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np

from stt.audio.types import FloatAudio


class VADEvent(StrEnum):
    NONE = "none"
    SPEECH_STARTED = "speech.started"
    SPEECH_ENDED = "speech.ended"


@dataclass
class EnergyVAD:
    sample_rate: int = 16_000
    threshold: float = 0.015
    min_speech_ms: int = 200
    min_silence_ms: int = 500
    speaking: bool = False
    _speech_samples: int = 0
    _silence_samples: int = 0

    def process(self, audio: FloatAudio) -> VADEvent:
        if audio.size == 0:
            return VADEvent.NONE
        rms = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
        if rms >= self.threshold:
            self._speech_samples += audio.size
            self._silence_samples = 0
            if (
                not self.speaking
                and self._speech_samples >= self.sample_rate * self.min_speech_ms / 1000
            ):
                self.speaking = True
                return VADEvent.SPEECH_STARTED
            return VADEvent.NONE
        self._silence_samples += audio.size
        if not self.speaking:
            self._speech_samples = 0
        if self.speaking and self._silence_samples >= self.sample_rate * self.min_silence_ms / 1000:
            self.speaking = False
            self._speech_samples = 0
            self._silence_samples = 0
            return VADEvent.SPEECH_ENDED
        return VADEvent.NONE

    def reset(self) -> None:
        self.speaking = False
        self._speech_samples = 0
        self._silence_samples = 0
