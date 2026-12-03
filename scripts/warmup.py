from __future__ import annotations

from stt.core.config import Settings
from stt.engine.factory import create_engine


def main() -> None:
    engine = create_engine(Settings())
    engine.load_model()
    engine.warmup()
    print(engine.get_health_status())


if __name__ == "__main__":
    main()
