"""Smoke-тесты нормализации цветов."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness_check.colors import normalize_color


def test_atomic_ru():
    assert normalize_color("Б") == "WH"
    assert normalize_color("Ч") == "BK"


def test_atomic_en():
    assert normalize_color("WH") == "WH"
    assert normalize_color("bk") == "BK"


def test_compound_slash():
    assert normalize_color("WH/BK") == "WH-BK"
    assert normalize_color("SA/BK") == "PK-BK"


def test_compound_dash():
    assert normalize_color("WH-BK") == "WH-BK"


def test_empty():
    assert normalize_color("") == ""
