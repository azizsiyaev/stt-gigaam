# Benchmarking

Accuracy input is JSONL with `id`, `audio_path`, `text`, `language`, `domain`, and `duration_seconds`. Keep Russian/Uzbek, clean/telephone/noisy/banking, and held-out subsets separate. `benchmarks/accuracy/run.py` computes corpus-level WER/CER and edit counts with a documented Unicode/apostrophe normalization. Add punctuation-sensitive reports separately.

Concurrency tests pace PCM packets in real time. Run 1, 2, 5, 10, 15, and 20 clients with Russian, Uzbek, mixed, silence, disconnect, and file-plus-stream scenarios. Capture p50/p90/p95/p99/max, CPU/GPU/RAM/VRAM, queue lag, errors, dropped packets, and transcript parity. Deliberate playback time is not inference time.

Never copy upstream model-card accuracy into measured columns. Preserve raw JSON/CSV outputs with hardware, image digest, model revision, backend, precision, and context.
