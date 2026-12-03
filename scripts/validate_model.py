from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from stt.audio.decoder import decode_audio_file
from stt.core.config import Settings
from stt.engine.factory import create_engine


async def validate(audio: Path | None) -> None:
    settings = Settings()
    engine = create_engine(settings)
    engine.load_model()
    engine.warmup()
    stream = engine.create_stream("auto", settings.future_context_ms)
    stream.process_audio(np.zeros(3_200, dtype=np.float32))
    stream.finalize()
    if audio:
        decoded = await decode_audio_file(audio.read_bytes())
        result = engine.transcribe_file(decoded.waveform, "auto")
        print(result)
    print(engine.get_model_info())
    engine.close()


def main() -> None:
    import asyncio

    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=Path)
    args = parser.parse_args()
    asyncio.run(validate(args.audio))


if __name__ == "__main__":
    main()
