"""Golden end-to-end сверка на синтетических фикстурах."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.pipeline import compare, load_bom, load_tcl


FIXTURES = ROOT / "tests" / "fixtures"
GOLDEN = FIXTURES / "golden"


def test_golden_sample_compare(tmp_path):
    bom = load_bom(FIXTURES / "sample_bom.xlsx", "2")
    tcl = load_tcl(FIXTURES / "sample.tcl")
    assert "CPN_A" in bom.schema["partnum_cols"]

    result = compare(bom, tcl, "CPN_A", reports_root=tmp_path)
    assert result.excel_count == 3
    assert result.perfect == 2
    assert len(result.errors) == 0
    assert len(result.missing) == 1  # W999 deleted / absent as active

    golden_report = (GOLDEN / "report_sample.txt").read_text(encoding="utf-8")
    # Сравниваем тело отчёта без путей — содержимое должно совпасть
    assert result.report_text == golden_report
    assert result.report_path.is_file()
    assert result.success_path.is_file()


def test_match_named_and_numeric():
    bom = load_bom(FIXTURES / "sample_bom.xlsx", "2")
    tcl = load_tcl(FIXTURES / "sample.tcl")
    result = compare(bom, tcl, "CPN_A", reports_root=ROOT / "reports" / "_test")
    # W100 index match, W101 named :SPL1
    assert result.perfect >= 2
