# Multilingual Streaming STT

Self-hosted, production-oriented streaming speech recognition for Russian and Uzbek using the mandatory [`ai-sage/GigaAM-Multilingual-v2`](https://huggingface.co/ai-sage/GigaAM-Multilingual-v2) RNN-T model.

The service provides genuine stateful GigaAM streaming, an offline transcription API, a React microphone/file demo, CPU and NVIDIA GPU images, Prometheus/Grafana monitoring, SonarQube configuration, accuracy tooling, and real-time concurrency load testing. The model is pinned to the immutable `rnnt` revision `c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8`; the audited upstream GigaAM source revision is `e9bbf2e773eedd217c6f0d3b89b9728c41332b7d`.

## Current validation status

The application and deterministic contract suite can be validated without model downloads. Real GigaAM inference, accuracy, GPU, ONNX parity, and 10-stream hardware claims require the corresponding model artifacts, licensed evaluation audio, and target hardware. No unexecuted result is presented as measured. See [performance_report.md](docs/performance_report.md).

## Architecture

```mermaid
flowchart LR
  Browser[React demo / clients] -->|binary PCM + JSON control| WS[FastAPI WebSocket]
  Browser -->|multipart audio| REST[FastAPI REST]
  WS --> SM[Session manager]
  REST --> OT[Offline transcriber]
  SM --> AP[Audio: PCM buffer + stateful resampler + VAD]
  AP --> SCH[Bounded async scheduling]
  OT --> SCH
  SCH --> E[Inference interface]
  E --> PT[PyTorch CPU / CUDA]
  E --> ORT[ONNX Runtime CPU / CUDA]
  PT --> G[GigaAM Multilingual v2]
  ORT --> G
  WS --> M[Prometheus metrics]
  REST --> M
```

One model is loaded per service process. Every client receives an independent native upstream stream state. The API event loop never runs blocking inference. Streaming has priority because offline work is separately serialized. Partial events are **replacement hypotheses** for the current segment; final events are immutable.

## Local development

Requirements: Python 3.11 or 3.12, `uv`, Node 22, and FFmpeg.

```bash
cp .env.example .env
make install

# Fast deterministic development server (no model download)
INFERENCE_BACKEND=mock uv run uvicorn stt.main:app --reload --port 8010

# UI in a second terminal
make frontend
```

Open `http://localhost:5173`. Vite proxies REST and WebSocket requests to the local API on port `8010`. Microphone access requires localhost or HTTPS.

For actual PyTorch CPU inference:

```bash
uv sync --extra gigaam --extra torch --extra test
make download-model
make run-cpu
```

The first model preparation requires network access. Runtime can be offline when cache and code artifacts are present. Production should review and vendor the pinned `trust_remote_code` implementation.

### Apple Silicon Metal

Run the API directly on macOS with native ARM64 Python, FFmpeg, and PyTorch MPS. The Metal launcher selects `pytorch_mps` with FP32 and binds to loopback on port `8010` by default. It uses the existing model cache configuration and downloads the pinned checkpoint if needed.

```bash
make run-metal
# In a second terminal, after installing the frontend dependencies
make frontend
```

Open `http://localhost:5173` for the demo or `http://127.0.0.1:8010/docs` for the API. The `/v1/info` endpoint reports `device: "mps"` when using Metal.

## Docker deployments

Prepare `.env`, then:

```bash
# CPU; reference PyTorch backend needs no prior ONNX export
docker compose -f docker-compose.cpu.yml up -d --build

# NVIDIA GPU; requires NVIDIA Container Toolkit
docker compose -f docker-compose.gpu.yml up -d --build
```

Open the demo at `http://localhost:8091` or Swagger at `http://localhost:8091/docs`. The same port serves the UI, REST API, and WebSocket through Nginx. Set `STT_FRONTEND_PORT` in `.env` to change the published port. Both Compose files use one backend worker so the 776M-parameter weights are not duplicated. Scale by placing replicas based on measured capacity.

The CPU deployment defaults to the reference PyTorch implementation. Select `INFERENCE_BACKEND=onnx_cpu` only after exporting and validating the streaming ONNX artifacts in the mounted model volume. See [deployment_cpu.md](docs/deployment_cpu.md) and [deployment_gpu.md](docs/deployment_gpu.md).

## REST API

```bash
curl -F file=@speech.wav \
  -F language=ru \
  -F response_format=verbose_json \
  http://localhost:8091/v1/audio/transcriptions
```

Available endpoints:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Model readiness |
| GET | `/v1/info` | Service/backend metadata |
| GET | `/v1/models` | Model listing |
| GET | `/v1/languages` | `auto`, `ru`, `uz` |
| POST | `/v1/audio/transcriptions` | File transcription |
| WS | `/v1/audio/stream` | Native streaming |
| GET | `/metrics` | Prometheus exposition |

See [api.md](docs/api.md) and [streaming_protocol.md](docs/streaming_protocol.md).

## WebSocket example

With Docker, connect to `ws://localhost:8091/v1/audio/stream`. Use port `8010` when running the backend directly. Send a JSON `start` event, then binary mono PCM16LE frames. Do not base64-encode audio.

```json
{"type":"start","config":{"language":"auto","sample_rate":16000,"encoding":"pcm_s16le","channels":1,"enable_partial_results":true,"enable_vad":true,"future_context_ms":320}}
```

The server emits `session.started`, `speech.started`, `speech.ended`, `transcript.partial`, `transcript.final`, `session.completed`, and `session.error`. Send `{"type":"stop"}` to flush.

## Configuration

All settings are environment variables. Important controls include:

```text
DEVICE=cpu|cuda|mps
INFERENCE_BACKEND=mock|pytorch_cpu|pytorch_cuda|pytorch_mps|onnx_cpu|onnx_cuda
MODEL_PRECISION=fp32|fp16|int8
ALLOW_CPU_FALLBACK=false
FUTURE_CONTEXT_MS=160|320|640
MAX_CONCURRENT_STREAMS=10
STREAM_IDLE_TIMEOUT_SECONDS=60
MAX_STREAM_DURATION_SECONDS=3600
API_KEY_ENABLED=false
```

CUDA requests fail at startup when CUDA is unavailable. They never silently switch to CPU. YAML profiles in `configs/` can be loaded with `Settings.from_yaml()` for embedding or test workflows.

## Testing and quality

```bash
make test-unit       # fast unit and API contract tests with deterministic inference
make coverage        # line + branch coverage and coverage.xml
make typecheck       # Python and TypeScript
make lint
make test-e2e        # frontend tests
make test-integration  # downloads/loads actual model when configured
```

Optional services:

```bash
make monitoring      # Prometheus :9090, Grafana :3000
make sonarqube       # SonarQube :9000
make sonar-scan
```

## Benchmarks

Evaluation data is never committed. Validate a licensed JSONL manifest, then run:

```bash
uv run python scripts/prepare_datasets.py datasets/eval/manifest.jsonl
MANIFEST=datasets/eval/manifest.jsonl make benchmark-accuracy
AUDIO=datasets/eval/audio/ru_001.wav CLIENTS=10 make benchmark-concurrency
```

The concurrency client sends distinct sessions with real-time packet pacing. Run 1, 2, 5, 10, 15, and 20 client trials on each documented hardware target. See [benchmarking.md](docs/benchmarking.md).

## Security and privacy

The service does not persist audio or transcripts, does not log their content, uses shell-free FFmpeg execution, bounds upload/session size and duration, and supports constant-time API-key validation. Keep `/metrics`, `/v1/status`, Grafana, and SonarQube behind an authenticated network boundary. Do not put a privileged API key in the browser bundle. See [security.md](docs/security.md).

## Known limitations

- Automatic mode does not currently claim a reliable detected-language label because the verified upstream result does not expose one; the requested mode is returned only where appropriate.
- The energy VAD is a safe built-in endpointing baseline, not a claim of parity with neural GigaAM/Silero VAD.
- ONNX INT8 output is a candidate until streaming-state parity and WER/CER degradation are measured.
- SRT/VTT downloads are withheld unless the selected backend supplies verified timestamps.
- CPU support for 10 active real-time streams is hardware-dependent and is not claimed before the supplied load test passes on documented hardware.

Additional details: [architecture](docs/architecture.md), [testing](docs/testing.md), [troubleshooting](docs/troubleshooting.md), and [implementation status](docs/implementation_status.md).
