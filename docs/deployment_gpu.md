# GPU deployment

Install current NVIDIA drivers and NVIDIA Container Toolkit, then:

```bash
docker compose -f docker-compose.gpu.yml up -d --build
```

The default is PyTorch CUDA FP16 encoder inference on one visible GPU. If the requested CUDA device is unavailable, startup fails. Set `NVIDIA_VISIBLE_DEVICES` to constrain placement. ONNX CUDA must be separately exported and validated before selection.

For an RTX A6000, measure VRAM, p95 first-partial/finalization latency, sustained 10-stream RTF, and accuracy before increasing admission limits.
