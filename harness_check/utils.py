"""Общие утилиты для Excel/TCL."""
from __future__ import annotations

import re

import pandas as pd


def is_x_marked(value) -> bool:
    """Надёжная проверка отметки X (устойчива к артефактам Excel)."""
    if pd.isna(value):
        return False
    val = str(value).strip().upper()
    val = val.replace("|", "").replace(" ", "")
    return val in ("X", "TRUE", "1")


def safe_str(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def clean_cavity(value) -> str:
    """Убирает только хвостовой .0 от float Excel (10.0→10), не ломая 10.05."""
    s = safe_str(value).upper()
    return re.sub(r"\.0$", "", s).strip()


def clean_wire_id(value) -> str:
    s = safe_str(value)
    if s.lower() in ("", "nan", "none"):
        return ""
    return re.sub(r"\.0$", "", s)


def parse_composite_index(tcl_dp) -> list[str]:
    if not tcl_dp or pd.isna(tcl_dp):
        return []
    tcl_dp = str(tcl_dp).strip().upper()
    if re.match(r"^[A-Z]?\d+[A-Z]?$", tcl_dp, re.IGNORECASE):
        return [tcl_dp]
    return [p.strip().upper() for p in re.split(r"[|.]+", tcl_dp) if p.strip()]


def extract_index(text):
    if pd.isna(text):
        return None
    text = str(text).strip().upper()
    match = re.search(r"\(([^)]+)\)", text)
    if match:
        idx = match.group(1).strip().upper()
        return str(int(idx)) if idx.isdigit() else idx
    if "/" in text:
        return text.split("/")[-1].strip().upper()
    return text


def normalize_name(name) -> str:
    """Убирает номер позиции в скобках для сравнения."""
    if pd.isna(name):
        return ""
    name = str(name).strip().upper()
    name = re.sub(r"\([^)]*\)", "", name)
    name = re.sub(r"/[LR]$", "", name)
    return name.strip()
