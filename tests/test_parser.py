"""Smoke-тесты парсера адресов TCL."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness_check.tcl.parser import classify_address, parse_tcl_file, universal_parser


def test_classify_connector_plus_not_tech():
    """D+/1 — не tech-маркер (в отличие от 65_2+/22.36)."""
    addr = classify_address("D+/1")
    assert addr["is_technical"] is False
    assert addr["type"] == "numeric"
    assert addr["dp"] == "D+"
    assert addr["cav"] == "1"


def test_classify_tech_twin_dp():
    addr = classify_address("65_2+/22.36")
    assert addr["is_technical"] is True
    assert addr["type"] == "numeric"
    assert addr["dp"] == "65_2"
    assert addr["cav"] == "22.36"


def test_classify_trailing_plus_tech():
    addr = classify_address("80/9+")
    assert addr["is_technical"] is True
    assert addr["type"] == "numeric"
    assert addr["dp"] == "80"
    assert addr["cav"] == "9"


def test_classify_underscore_address():
    addr = classify_address("11B_6")
    assert addr["type"] == "numeric"
    assert addr["dp"] == "11B"
    assert addr["cav"] == "6"


def test_universal_c_dialect_compound_color():
    res = universal_parser("C (W102-WH/BK; 12/5, 30/6);")
    assert res["type"] == "CONNECTION"
    assert res["wire"] == "W102"
    assert res["color"] == "WH-BK"
    assert len(res["addresses"]) == 2


def test_parse_sample_fixture():
    path = ROOT / "tests" / "fixtures" / "sample.tcl"
    tcl_data, tcl_all, deleted = parse_tcl_file(str(path))
    assert tcl_all >= 5
    assert "W999" in deleted
    assert "W100" in tcl_data
