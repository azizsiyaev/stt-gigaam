from __future__ import annotations

from collections import deque

import numpy as np

from stt.audio.types import FloatAudio


class PCM16Buffer:
    """Converts packetized little-endian PCM while preserving split samples."""

    def __init__(self) -> None:
        self._remainder = b""

    def push(self, data: bytes) -> FloatAudio:
        joined = self._remainder + data
        even = len(joined) - (len(joined) % 2)
        self._remainder = joined[even:]
        if even == 0:
            return np.empty(0, dtype=np.float32)
        return np.frombuffer(joined[:even], dtype="<i2").astype(np.float32) / 32768.0

    def finalize(self) -> None:
        if self._remainder:
            raise ValueError("incomplete PCM sample at end of stream")

    def reset(self) -> None:
        self._remainder = b""


class AudioPreRoll:
    def __init__(self, max_samples: int) -> None:
        self.max_samples = max(0, max_samples)
        self._parts: deque[FloatAudio] = deque()
        self._size = 0

    def append(self, audio: FloatAudio) -> None:
        if self.max_samples == 0 or audio.size == 0:
            return
        self._parts.append(audio.copy())
        self._size += audio.size
        while self._size > self.max_samples and self._parts:
            excess = self._size - self.max_samples
            first = self._parts[0]
            if first.size <= excess:
                self._parts.popleft()
                self._size -= first.size
            else:
                self._parts[0] = first[excess:].copy()
                self._size -= excess

    def take(self) -> FloatAudio:
        value = np.concatenate(tuple(self._parts)) if self._parts else np.empty(0, np.float32)
        self.clear()
        return value

    def clear(self) -> None:
        self._parts.clear()
        self._size = 0
