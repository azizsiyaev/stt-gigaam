from __future__ import annotations

import argparse
from pathlib import Path

from transformers import AutoModel

from stt.core.config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Export pinned GigaAM graphs to ONNX")
    parser.add_argument("--output", type=Path, default=Path("models/onnx"))
    parser.add_argument("--streaming", action="store_true")
    parser.add_argument("--future-context-ms", type=int, choices=(160, 320, 640), default=320)
    args = parser.parse_args()
    settings = Settings(inference_backend="pytorch_cpu")
    args.output.mkdir(parents=True, exist_ok=True)
    model = AutoModel.from_pretrained(
        settings.model_id,
        revision=settings.model_revision,
        trust_remote_code=True,
        cache_dir=str(settings.model_cache_dir),
        device="cpu",
        fp16_encoder=False,
        language=settings.default_language,
    ).eval()
    result = model.to_onnx(
        str(args.output),
        streaming=args.streaming,
        future_context_ms=args.future_context_ms if args.streaming else None,
    )
    print(result)


if __name__ == "__main__":
    main()
