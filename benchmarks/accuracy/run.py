from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

import httpx
from jiwer import process_characters, process_words


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().replace("\u2019", "'").replace("\u02bb", "'")
    return " ".join(re.sub(r"[^\w' ]", " ", text, flags=re.UNICODE).split())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--url", default="http://localhost:8010")
    parser.add_argument("--output", type=Path, default=Path("benchmarks/reports/accuracy.json"))
    args = parser.parse_args()
    rows = [
        json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line
    ]
    references: list[str] = []
    hypotheses: list[str] = []
    failures = 0
    with httpx.Client(timeout=300) as client:
        for row in rows:
            path = args.manifest.parent / row["audio_path"]
            try:
                response = client.post(
                    f"{args.url}/v1/audio/transcriptions",
                    files={"file": (path.name, path.read_bytes())},
                    data={"language": row["language"], "response_format": "json"},
                )
                response.raise_for_status()
                hypotheses.append(normalize(response.json()["text"]))
                references.append(normalize(row["text"]))
            except Exception:
                failures += 1
    words = process_words(references, hypotheses)
    chars = process_characters(references, hypotheses)
    report = {
        "samples": len(rows),
        "evaluated": len(references),
        "failures": failures,
        "wer": words.wer,
        "cer": chars.cer,
        "substitutions": words.substitutions,
        "deletions": words.deletions,
        "insertions": words.insertions,
        "total_audio_seconds": sum(float(row["duration_seconds"]) for row in rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
