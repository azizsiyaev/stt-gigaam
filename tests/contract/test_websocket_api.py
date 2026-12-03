from __future__ import annotations

import json


def _start(socket, language: str = "ru") -> dict[str, object]:
    socket.send_json(
        {
            "type": "start",
            "config": {
                "language": language,
                "sample_rate": 16000,
                "encoding": "pcm_s16le",
                "channels": 1,
                "enable_partial_results": True,
                "enable_vad": False,
                "future_context_ms": 320,
            },
        }
    )
    return socket.receive_json()


def test_stream_protocol_partial_and_final(client) -> None:
    with client.websocket_connect("/v1/audio/stream") as socket:
        started = _start(socket)
        assert started["type"] == "session.started"
        assert started["partial_semantics"] == "replacement"
        socket.send_bytes(b"\x00\x00" * 320)
        partial = socket.receive_json()
        assert partial["type"] == "transcript.partial"
        assert partial["revision"] == 1
        socket.send_text(json.dumps({"type": "stop"}))
        final = socket.receive_json()
        complete = socket.receive_json()
        assert final["type"] == "transcript.final"
        assert complete["type"] == "session.completed"


def test_stream_requires_start_message(client) -> None:
    with client.websocket_connect("/v1/audio/stream") as socket:
        socket.send_json({"type": "ping"})
        error = socket.receive_json()
        assert error["type"] == "session.error"
