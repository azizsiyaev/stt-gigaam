from __future__ import annotations

import argparse
from pathlib import Path

from onnxruntime.quantization import QuantType, quantize_dynamic


def main() -> None:
    parser = argparse.ArgumentParser(description="Create dynamic INT8 ONNX candidates")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    files = sorted(args.source.glob("*.onnx"))
    if not files:
        raise SystemExit(f"No ONNX files found in {args.source}")
    args.destination.mkdir(parents=True, exist_ok=True)
    for source in files:
        target = args.destination / source.name
        quantize_dynamic(source, target, weight_type=QuantType.QInt8)
        print(target)
    print(
        "Quantized graphs are candidates only; validate WER/CER and streaming "
        "parity before production."
    )


if __name__ == "__main__":
    main()
