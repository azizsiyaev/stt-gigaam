# Troubleshooting

**CUDA requested but unavailable:** verify `nvidia-smi`, Container Toolkit, Compose GPU reservations, and visible-device settings. The service intentionally does not fall back.

**ONNX manifest missing:** run `scripts/export_onnx.py --streaming`, mount the resulting directory, and confirm the manifest and all graph files share the same prefix.

**Readiness remains 503:** inspect structured startup logs. The most common causes are absent artifacts, remote-code dependency mismatch, insufficient RAM/VRAM, or an unsupported provider.

**Microphone fails:** use HTTPS or localhost, grant browser permission, choose an active input, and check that the reverse proxy forwards WebSocket upgrades.

**8 kHz telephone quality:** keep the client rate at 8000 so the server performs one stateful conversion; do not upsample twice. Benchmark with held-out telephone audio.
