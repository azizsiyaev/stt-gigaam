from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import snapshot_download

DEFAULT_MODEL = "ai-sage/GigaAM-Multilingual-v2"
DEFAULT_REVISION = "c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the pinned GigaAM model for offline use")
    parser.add_argument("--model-id", default=DEFAULT_MODEL)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--cache-dir", type=Path, default=Path("models"))
    args = parser.parse_args()
    path = snapshot_download(
        repo_id=args.model_id,
        revision=args.revision,
        cache_dir=args.cache_dir,
        local_files_only=False,
    )
    print(path)


if __name__ == "__main__":
    main()
