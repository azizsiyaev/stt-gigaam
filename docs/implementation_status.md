# Implementation status

## Implemented

- Native stateful GigaAM PyTorch and ONNX stream adapters.
- Russian, Uzbek, and automatic language configuration.
- Binary PCM WebSocket protocol with partial/final results and lifecycle cleanup.
- Multipart file transcription and safe FFmpeg decoding.
- Stateful live resampling, bounded PCM handling, and baseline endpointing.
- Atomic 10-session admission limit, idle/duration limits, and offline isolation.
- React AudioWorklet microphone UI and file upload UI.
- CPU/GPU/frontend images, Compose files, metrics, Grafana, SonarQube, CI, and benchmark clients.
- Deterministic unit/API/contract tests.

## Partially validated

- Local code quality and deterministic tests: results are recorded in the delivery report after execution.
- Model integration: upstream API/source audited; actual 776M checkpoint execution depends on model download and compatible hardware.

## Unverified or hardware/data blocked

- RTX A6000 CUDA/FP16 and ONNX CUDA execution.
- ONNX graph export/INT8 accuracy parity.
- Russian and Uzbek WER/CER on licensed held-out data.
- 10 active real-time streams and endurance acceptance criteria.
- SonarQube Quality Gate execution against a running server.
- Browser E2E with fake microphone media.

These remain unverified, not passed.
