from __future__ import annotations

import numpy as np

from stt.audio.types import FloatAudio


class StreamingLinearResampler:
    """Bounded stateful resampler for live PCM; file decoding uses FFmpeg's sinc resampler."""

    def __init__(self, source_rate: int, target_rate: int = 16_000) -> None:
        if source_rate <= 0 or target_rate <= 0:
            raise ValueError("sample rates must be positive")
        self.source_rate = source_rate
        self.target_rate = target_rate
        self._step = source_rate / target_rate
        self._position = 0.0
        self._previous: FloatAudio | None = None

    def process(self, samples: FloatAudio) -> FloatAudio:
        values = np.asarray(samples, dtype=np.float32).reshape(-1)
        if values.size == 0:
            return values
        if self.source_rate == self.target_rate:
            return values.copy()
        combined = values if self._previous is None else np.concatenate((self._previous, values))
        if combined.size < 2:
            self._previous = combined[-1:].copy()
            return np.empty(0, dtype=np.float32)
        positions = np.arange(self._position, combined.size - 1, self._step, dtype=np.float64)
        left = positions.astype(np.int64)
        fraction = positions - left
        output = combined[left] * (1.0 - fraction) + combined[left + 1] * fraction
        next_position = self._position + len(positions) * self._step
        self._position = next_position - (combined.size - 1)
        self._previous = combined[-1:].copy()
        return output.astype(np.float32, copy=False)

    def reset(self) -> None:
        self._position = 0.0
        self._previous = None
