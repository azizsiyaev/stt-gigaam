from __future__ import annotations

import numpy as np
import pytest

from stt.audio.buffer import AudioPreRoll, PCM16Buffer
from stt.audio.resampler import StreamingLinearResampler
from stt.audio.vad import EnergyVAD, VADEvent
from stt.audio.validation import validate_stream_format
from stt.core.exceptions import InvalidAudioError


def test_pcm_buffer_preserves_split_sample() -> None:
    buffer = PCM16Buffer()
    assert buffer.push(b"\x00").size == 0
    result = buffer.push(b"\x40\x00\xc0")
    np.testing.assert_allclose(result, [0.5, -0.5])
    buffer.finalize()


def test_pcm_buffer_rejects_dangling_byte() -> None:
    buffer = PCM16Buffer()
    buffer.push(b"\x01")
    with pytest.raises(ValueError, match="incomplete"):
        buffer.finalize()


def test_streaming_resampler_is_packet_boundary_stable() -> None:
    signal = np.linspace(-1, 1, 4_800, dtype=np.float32)
    whole = StreamingLinearResampler(48_000).process(signal)
    chunked_resampler = StreamingLinearResampler(48_000)
    chunked = np.concatenate(
        [chunked_resampler.process(part) for part in np.array_split(signal, 17)]
    )
    assert abs(len(whole) - len(chunked)) <= 1
    np.testing.assert_allclose(
        chunked[: min(len(whole), len(chunked))], whole[: len(chunked)], atol=1e-5
    )


def test_vad_transitions() -> None:
    vad = EnergyVAD(threshold=0.01, min_speech_ms=100, min_silence_ms=100)
    assert vad.process(np.ones(1_600, np.float32) * 0.1) == VADEvent.SPEECH_STARTED
    assert vad.process(np.zeros(1_600, np.float32)) == VADEvent.SPEECH_ENDED


def test_preroll_is_bounded() -> None:
    roll = AudioPreRoll(5)
    roll.append(np.arange(4, dtype=np.float32))
    roll.append(np.arange(4, 8, dtype=np.float32))
    np.testing.assert_array_equal(roll.take(), [3, 4, 5, 6, 7])


def test_stream_validation() -> None:
    validate_stream_format(8_000, 1, "pcm_s16le")
    with pytest.raises(InvalidAudioError):
        validate_stream_format(12_345, 1, "pcm_s16le")
