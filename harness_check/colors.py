"""Нормализация цветов проводников."""
from __future__ import annotations

import pandas as pd

# Только атомарные токены. Составные цвета всегда режутся по / или -.
COLOR_MAPPING = {
    # RU
    "Б": "WH",
    "Ч": "BK",
    "Р": "PK",
    "Ф": "VT",
    "К": "RD",
    "З": "GN",
    "Г": "BU",
    "С": "GY",
    "О": "OG",
    "Ж": "YE",
    "КОР": "BN",
    "БЕЖ": "BJ",
    "БЛ": "BU",
    "ВТ": "VT",
    "СА": "PK",
    "НО": "BK",
    "МА": "BN",
    "БА": "WH",
    "ЙЕ": "YE",
    "ФИ": "VT",
    "ГР": "GY",
    "БР": "BN",
    "ГН": "GN",
    # EN / IEC-like
    "PK": "PK",
    "BK": "BK",
    "WH": "WH",
    "GN": "GN",
    "RD": "RD",
    "YE": "YE",
    "BU": "BU",
    "VT": "VT",
    "OG": "OG",
    "GY": "GY",
    "BN": "BN",
    "BJ": "BJ",
    "SA": "PK",
    "PN": "PK",
    "BA": "WH",
    "WS": "WH",
    "NO": "BK",
    "SW": "BK",
    "MA": "BN",
    "BR": "BN",
    "RG": "RD",
    "RT": "RD",
    "VE": "GN",
    "VI": "VT",
    "BE": "BU",
    "BL": "BU",
    "JA": "YE",
    "GE": "YE",
    "OR": "OG",
    "GR": "GY",
}


def normalize_color(color: str) -> str:
    if pd.isna(color):
        return ""
    color_orig = str(color).strip().upper()
    if not color_orig:
        return ""
    if color_orig in COLOR_MAPPING:
        return COLOR_MAPPING[color_orig]
    if "/" in color_orig or "-" in color_orig:
        sep = "/" if "/" in color_orig else "-"
        parts = [p.strip() for p in color_orig.split(sep) if p.strip()]
        translated = [COLOR_MAPPING.get(p, p) for p in parts]
        return "-".join(translated)
    return color_orig
