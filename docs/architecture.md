# Architecture

The service is a modular monolith with four boundaries: transport, session/application services, audio processing, and inference. FastAPI owns transport only. `SessionManager` enforces admission and lifetime. `StreamingSession` owns exactly one upstream native stream plus its PCM decoder, stateful resampler, and endpoint detector. `InferenceEngine` hides PyTorch and ONNX details.

## Streaming sequence

```mermaid
sequenceDiagram
  participant C as Client
  participant W as WebSocket
  participant S as Session
  participant G as Shared GigaAM model
  C->>W: start config
  W->>S: allocate independent native stream
  W-->>C: session.started
  loop binary packets
    C->>W: PCM16LE bytes
    W->>S: decode + resample + VAD
    S->>G: transcribe_partial(packet, state)
    G-->>S: incremental text piece
    S-->>C: replacement transcript.partial
  end
  C->>W: stop
  S->>G: flush(state)
  G-->>S: remaining text
  S-->>C: transcript.final
  S-->>C: session.completed
```

Upstream GigaAM pieces are incremental; the application accumulates them and exposes replacement partials. This avoids client-side word duplication. Endpoint finalization resets only that session's stream state.

## Concurrency

The API uses async I/O and moves inference to worker threads. Admission is atomic and bounded by `MAX_CONCURRENT_STREAMS`. Existing sessions are never evicted for a new connection. Offline transcription uses a separate semaphore so large files do not occupy every execution slot. A production GPU benchmark may justify a dedicated micro-batching scheduler; it is intentionally not invented without verified upstream batching semantics.

## Decisions

- One process/one model avoids multi-worker weight duplication.
- Model and upstream source revisions are immutable.
- Backend fallback is explicit, never silent.
- Metrics never use request/session identifiers as labels.
- Raw text and formatted text remain separate.
