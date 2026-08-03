"""Чтение BOM и определение схемы колонок."""
from __future__ import annotations

import io

import pandas as pd

from harness_check.utils import is_x_marked


def find_header_row(df_preview: pd.DataFrame, keywords: list) -> int:
    for idx in range(df_preview.shape[0]):
        row_text = " ".join(str(x) for x in df_preview.iloc[idx] if pd.notna(x))
        matches = sum(1 for kw in keywords if kw.lower() in row_text.lower())
        if matches >= 2:
            return idx
    return 0


def find_col(df: pd.DataFrame, variants: list):
    cols_lower = {str(c).lower(): c for c in df.columns}
    for v in variants:
        vl = v.lower()
        if vl in cols_lower:
            return cols_lower[vl]
        for cl, orig in cols_lower.items():
            if vl in cl:
                return orig
    return None


def detect_partnum_columns(df: pd.DataFrame, mode: str, base_columns: list) -> list:
    """Колонки партномеров / вариантов с отметками X."""
    partnum_cols: list = []

    if mode == "2":
        status_col = find_col(df, ["Status", "STATUS"])
        if status_col is not None:
            status_index = list(df.columns).index(status_col)
            partnum_cols = list(df.columns[status_index + 1 :])
    elif mode == "1":
        if base_columns:
            last_base = base_columns[-1]
            if last_base in df.columns:
                idx = list(df.columns).index(last_base)
                partnum_cols = list(df.columns[idx + 1 :])

    with_x = []
    for col in partnum_cols:
        try:
            if df[col].map(is_x_marked).any():
                with_x.append(col)
        except Exception:
            continue

    if with_x:
        return with_x

    base_set = set(base_columns)
    for col in df.columns:
        if col in base_set:
            continue
        try:
            if df[col].map(is_x_marked).any():
                with_x.append(col)
        except Exception:
            continue
    return with_x


def resolve_schema(df: pd.DataFrame, mode: str, verbose: bool = True) -> dict:
    if mode == "2":
        pairs = [
            ("wire", ["Name"]),
            ("color", ["Color"]),
            ("from_item", ["From Item"]),
            ("from_cavity", ["From Cavity"]),
            ("to_item", ["To Item"]),
            ("to_cavity", ["To Cavity"]),
        ]
    else:
        pairs = [
            ("wire", ["Wire Description", "Wire", "Description"]),
            ("color", ["Colour / Description", "Colour", "Color", "Wire Color"]),
            ("from_item", ["Drawing position 1", "From Item", "From Connector", "From"]),
            ("from_cavity", ["Cavity 1", "From Cavity", "Pin"]),
            ("to_item", ["Drawing position 2", "To Item", "To Connector", "To"]),
            ("to_cavity", ["Cavity 2", "To Cavity"]),
        ]

    schema = {}
    base_columns = []
    for key, variants in pairs:
        found = find_col(df, variants)
        schema[key] = found
        if found:
            base_columns.append(found)
            if verbose:
                print(f"✅ {key}: '{found}'")
        elif verbose:
            print(f"❌ {key}: не найдено (искали {variants})")

    missing = [k for k, v in schema.items() if v is None]
    if missing:
        raise RuntimeError(f"Не найдены обязательные колонки: {missing}")

    partnum_cols = detect_partnum_columns(df, mode, base_columns)
    if verbose:
        print(f"\n🔢 Колонок партномеров с X: {len(partnum_cols)}")
        for i, c in enumerate(partnum_cols, 1):
            x_count = int(df[c].map(is_x_marked).sum())
            print(f"   {i}. {c}  (X={x_count})")

    schema["base_columns"] = base_columns
    schema["partnum_cols"] = partnum_cols
    return schema


def load_bom_from_bytes(bom_bytes: bytes, mode: str, sheet_name=0):
    """Читает BOM, находит заголовки, возвращает (df_full, schema, header_row_idx)."""
    df_preview = pd.read_excel(
        io.BytesIO(bom_bytes), header=None, sheet_name=sheet_name, nrows=20, dtype=str
    )
    if mode == "1":
        keywords = ["Wire Description", "Colour", "Drawing position", "Cavity"]
    else:
        keywords = ["Name", "Color", "From Item", "To Item", "Cavity", "Status"]

    header_row_idx = find_header_row(df_preview, keywords)
    df_bom = pd.read_excel(
        io.BytesIO(bom_bytes),
        header=header_row_idx,
        sheet_name=sheet_name,
        dtype=str,
    )
    df_bom.columns = [str(col).strip().replace("\n", " ") for col in df_bom.columns]
    df_bom = df_bom.dropna(how="all").reset_index(drop=True)
    schema = resolve_schema(df_bom, mode, verbose=False)
    return df_bom, schema, header_row_idx


def make_work_frame(df_bom: pd.DataFrame, schema: dict) -> pd.DataFrame:
    work_cols = []
    seen = set()
    for c in schema["base_columns"] + schema["partnum_cols"]:
        if c not in seen and c in df_bom.columns:
            work_cols.append(c)
            seen.add(c)
    return df_bom[work_cols].copy()
