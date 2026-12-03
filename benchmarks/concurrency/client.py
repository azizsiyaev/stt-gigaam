from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
import wave
from pathlib import Path

import websockets


async def run_client(
    index: int, url: str, audio: bytes, sample_rate: int, packet_ms: int
) -> dict[str, object]:
    started = time.monotonic()
    first_partial = None
    final_at = None
    error = None
    async with websockets.connect(url, max_size=2**20) as socket:
        await socket.send(
            json.dumps(
                {
                    "type": "start",
                    "config": {
                        "language": "auto",
                        "sample_rate": sample_rate,
                        "encoding": "pcm_s16le",
                        "channels": 1,
                        "enable_partial_results": True,
                        "enable_vad": False,
                        "future_context_ms": 320,
                    },
                }
            )
        )
        await socket.recv()
        packet_bytes = int(sample_rate * packet_ms / 1000) * 2

        async def receive() -> None:
            nonlocal first_partial, final_at, error
            async for raw in socket:
                event = json.loads(raw)
                if event["type"] == "transcript.partial" and first_partial is None:
                    first_partial = time.monotonic()
                elif event["type"] == "transcript.final":
                    final_at = time.monotonic()
                elif event["type"] == "session.error":
                    error = event["error"]

        receiver = asyncio.create_task(receive())
        for offset in range(0, len(audio), packet_bytes):
            await socket.send(audio[offset : offset + packet_bytes])
            await asyncio.sleep(packet_ms / 1000)
        stop_at = time.monotonic()
        await socket.send(json.dumps({"type": "stop"}))
        await receiver
    return {
        "client": index,
        "first_partial_ms": (first_partial - started) * 1000 if first_partial else None,
        "stop_to_final_ms": (final_at - stop_at) * 1000 if final_at else None,
        "error": error,
    }


async def main_async(args: argparse.Namespace) -> None:
    with wave.open(str(args.audio), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("benchmark input must be mono PCM16 WAV")
        sample_rate, audio = wav.getframerate(), wav.readframes(wav.getnframes())
    results = await asyncio.gather(
        *(run_client(i, args.url, audio, sample_rate, args.packet_ms) for i in range(args.clients))
    )
    latencies = [row["stop_to_final_ms"] for row in results if row["stop_to_final_ms"] is not None]
    report = {
        "clients": args.clients,
        "errors": sum(row["error"] is not None for row in results),
        "stop_to_final_p50_ms": statistics.median(latencies) if latencies else None,
        "results": results,
    }
    print(json.dumps(report, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--url", default="ws://localhost:8010/v1/audio/stream")
    parser.add_argument("--clients", type=int, default=10)
    parser.add_argument("--packet-ms", type=int, default=20)
    asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    main()
