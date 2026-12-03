# Engineering delivery report

## Architecture

The delivered modular monolith separates FastAPI transport, application/session services, audio processing, inference adapters, and observability. One pinned GigaAM Multilingual v2 model is shared per process; every WebSocket owns an independent native stateful stream. Blocking inference runs outside the event loop. Admission is atomic and bounded, and offline work is separately serialized.

## Implementation status

Completed and locally validated: REST/WebSocket contracts, binary PCM ingestion, stateful resampling, stream lifecycle, capacity protection, safe FFmpeg file decoding, mock-backed application behavior, frontend compilation/UI logic, CPU/GPU Compose schemas, metrics, Grafana, SonarQube configuration, lockfiles, linting, and type checking.

Implemented but not executed against weights/hardware: actual 776M PyTorch/ONNX inference, CUDA, ONNX export, INT8 candidates, real-model integration tests, and Playwright browser execution.

Blocked by unavailable inputs: licensed Russian/Uzbek held-out audio, target CPU specification, RTX A6000, a running SonarQube instance, and browser binaries.

## Accuracy results

Not measured. WER/CER is intentionally reported as unavailable until a licensed held-out manifest is provided and `benchmarks/accuracy/run.py` is executed. Upstream published values are not presented as local measurements.

## Performance and concurrency results

Not measured on target inference hardware. The 10-stream capability is implemented as an admission/default configuration and covered for lifecycle/capacity logic, but is not claimed as a sustained real-time hardware result. Use `benchmarks/concurrency/client.py` at 1/2/5/10/15/20 clients.

## Executed testing results

- Backend: 31 tests passed, 0 failed, 0 skipped in the selected unit/contract suite.
- Backend combined coverage: 86.06% (line/branch combined report); strict configured gate passed.
- Frontend: 10 Vitest tests passed, 0 failed.
- Frontend coverage: 88.88% lines, 77.89% branches.
- Ruff: passed.
- MyPy strict: passed for 30 source files.
- TypeScript: passed.
- ESLint: passed with zero warnings.
- Vite production build: passed.
- Docker Compose schema checks: CPU, GPU, monitoring, and SonarQube passed.
- npm audit: zero known vulnerabilities after patched toolchain resolution.
- pip-audit: zero known vulnerabilities in the installed locked environment (the local project itself is correctly skipped because it is not a PyPI distribution).
- SonarQube Quality Gate: not executed (no server/token).
- Real-model integration/GPU/accuracy/load/Playwright: not executed, not reported as passed.

## Provisional production configuration

Start with GPU PyTorch FP16 encoder, 320 ms context, explicit `ru`/`uz` when known, one service process per GPU, and `MAX_CONCURRENT_STREAMS=10`. This is a conservative starting point based on verified upstream capabilities, not a measured recommendation. Promote ONNX or INT8 only after parity/accuracy benchmarks. CPU hardware and final concurrency limits must be selected from retained load-test evidence.

## Deployment

```bash
cp .env.example .env
docker compose -f docker-compose.cpu.yml up -d --build
# or on an NVIDIA host
docker compose -f docker-compose.gpu.yml up -d --build
```

Open `http://localhost:8091` for the demo or `http://localhost:8091/docs` for the API documentation. CPU defaults to `pytorch_cpu`. Select `onnx_cpu` only after exporting and validating artifacts in the persistent model volume.
