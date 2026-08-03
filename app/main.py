"""Точка входа GUI."""
from __future__ import annotations

import sys
from pathlib import Path

# Корень проекта в sys.path при запуске как python app/main.py
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main() -> None:
    from app.gui import run_app

    run_app()


if __name__ == "__main__":
    main()
