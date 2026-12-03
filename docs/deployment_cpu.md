# CPU deployment

Export and validate the ONNX streaming graph before selecting `onnx_cpu`. Persist the model/export directory at `/models`. Start with:

```bash
docker compose -f docker-compose.cpu.yml up -d --build
```

Tune `CPU_INTRA_OP_THREADS` per physical core/NUMA topology and keep inter-op threads low. Validate FP32 first. Treat INT8 as experimental until the same held-out manifest demonstrates no more than one absolute WER percentage point degradation and streaming-state parity.

The required CPU for 10 streams must be chosen from measured 10-client runs. Record CPU model, sockets, core count, RAM, OS, container limits, RTF, p95/p99 latency, and error rate.
