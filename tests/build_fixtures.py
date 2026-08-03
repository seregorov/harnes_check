"""Создаёт sample_bom.xlsx и golden-отчёты для тестов."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.pipeline import compare, load_bom, load_tcl

FIXTURES = ROOT / "tests" / "fixtures"
GOLDEN = FIXTURES / "golden"


def build_bom() -> Path:
    # Режим 2: Name, Color, From Item, From Cavity, To Item, To Cavity, Status, CPN_*
    rows = [
        ["Name", "Color", "From Item", "From Cavity", "To Item", "To Cavity", "Status", "CPN_A"],
        ["W100", "WH", "CONN(10)", "1", "CONN(20)", "2", "OK", "X"],
        ["W101", "BK", "CONN(11)", "3", "SPL1", "1", "OK", "X"],
        ["W999", "RD", "CONN(99)", "1", "CONN(98)", "2", "OK", "X"],
        ["W050", "GN", "CONN(1)", "1", "CONN(2)", "2", "OK", ""],
    ]
    df = pd.DataFrame(rows)
    out = FIXTURES / "sample_bom.xlsx"
    # Без заголовка pandas — первая строка станет header при чтении через наш loader
    # Пишем с header=None чтобы первая строка была заголовком в файле как данные строки 0
    df.to_excel(out, index=False, header=False, engine="openpyxl")
    return out


def build_golden() -> None:
    GOLDEN.mkdir(parents=True, exist_ok=True)
    bom = load_bom(FIXTURES / "sample_bom.xlsx", "2")
    tcl = load_tcl(FIXTURES / "sample.tcl")
    result = compare(bom, tcl, "CPN_A", reports_root=GOLDEN / "_run")
    (GOLDEN / "report_sample.txt").write_text(result.report_text, encoding="utf-8")
    (GOLDEN / "success_sample.txt").write_text(result.success_text, encoding="utf-8")
    print("BOM:", FIXTURES / "sample_bom.xlsx")
    print("Golden report written")
    print(result.summary)


if __name__ == "__main__":
    build_bom()
    build_golden()
