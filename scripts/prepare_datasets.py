from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED = {"id", "audio_path", "text", "language", "domain", "duration_seconds"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an evaluation JSONL manifest")
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    count = 0
    for line_number, line in enumerate(args.manifest.read_text(encoding="utf-8").splitlines(), 1):
        row = json.loads(line)
        missing = REQUIRED - row.keys()
        if missing:
            raise ValueError(f"line {line_number}: missing {sorted(missing)}")
        audio = args.manifest.parent / row["audio_path"]
        if not audio.is_file():
            raise FileNotFoundError(f"line {line_number}: {audio}")
        if row["language"] not in {"ru", "uz"}:
            raise ValueError(f"line {line_number}: unsupported language")
        count += 1
    print(f"Validated {count} samples")


if __name__ == "__main__":
    main()
