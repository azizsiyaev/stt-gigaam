# WebSocket streaming protocol

Endpoint: `/v1/audio/stream`.

The first frame must be JSON `start`; later audio frames must be binary PCM signed 16-bit little-endian, mono, at one of 8/16/24/44.1/48 kHz. Packets may split a PCM sample; the server preserves one trailing byte until the next packet and rejects a dangling byte on explicit stop.

Control events are `stop`, `reset`, and `ping`. Server events are ordered per session. `transcript.partial.text` replaces the prior partial for its `segment_id`; `revision` increases monotonically within the segment. `transcript.final` is immutable. A VAD endpoint increments `segment_id` and starts fresh state without reconnecting.

Reconnection creates a new session and does not replay state. Clients must retain finalized text locally. Close codes: 4400 invalid protocol, 4401 authentication failure, normal completion 1000.

For browser authentication, do not embed privileged keys in frontend code. Terminate authenticated user sessions at a trusted gateway and inject service credentials server-side.
