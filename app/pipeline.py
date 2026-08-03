"""Оркестрация сверки BOM ↔ TCL без Colab-сессии."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from harness_check.compare.wire import collect_excel_rows, run_comparison
from harness_check.excel.schema import load_bom_from_bytes, make_work_frame
from harness_check.report.formatters import build_report_text, build_success_text
from harness_check.report.save import default_reports_root, save_reports
from harness_check.tcl.parser import parse_tcl_file
from harness_check.utils import is_x_marked


@dataclass
class BomSession:
    path: str
    mode: str
    df: pd.DataFrame
    schema: dict
    header_row_idx: int
    file_name: str


@dataclass
class TclSession:
    path: str
    file_name: str
    tcl_data: dict
    tcl_all: int
    deleted: set


@dataclass
class CompareResult:
    cpn: str
    perfect: int
    errors: list
    missing: list
    successes: list
    excel_count: int
    report_path: Path
    success_path: Path
    report_text: str
    success_text: str

    @property
    def summary(self) -> str:
        return (
            f"CPN: {self.cpn} | проводов с X: {self.excel_count}\n"
            f"OK: {self.perfect} | ошибок: {len(self.errors)} | "
            f"нет в TCL: {len(self.missing)}\n"
            f"Отчёт: {self.report_path}\n"
            f"Успехи: {self.success_path}"
        )


def load_bom(path: str | Path, mode: str) -> BomSession:
    """Читает Excel BOM с диска. mode: '1' (цветной) или '2' (инженерский)."""
    mode = str(mode).strip()
    if mode not in ("1", "2"):
        raise ValueError("Режим BOM должен быть '1' или '2'")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"BOM не найден: {path}")
    bom_bytes = path.read_bytes()
    df_bom, schema, header_row_idx = load_bom_from_bytes(bom_bytes, mode)
    df = make_work_frame(df_bom, schema)
    return BomSession(
        path=str(path),
        mode=mode,
        df=df,
        schema=schema,
        header_row_idx=header_row_idx,
        file_name=path.name,
    )


def load_tcl(path: str | Path) -> TclSession:
    """Читает и разбирает TCL/TSL с диска."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"TCL не найден: {path}")
    tcl_data, tcl_all, deleted = parse_tcl_file(str(path))
    return TclSession(
        path=str(path),
        file_name=path.name,
        tcl_data=tcl_data,
        tcl_all=tcl_all,
        deleted=deleted,
    )


def list_cpn_columns(bom: BomSession) -> list[str]:
    """Колонки партномеров с отметками X."""
    return list(bom.schema.get("partnum_cols") or [])


def cpn_x_counts(bom: BomSession) -> list[tuple[str, int]]:
    """Список (имя колонки, число X) для UI."""
    result = []
    for col in list_cpn_columns(bom):
        x_count = int(bom.df[col].map(is_x_marked).sum())
        result.append((col, x_count))
    return result


def compare(
    bom: BomSession,
    tcl: TclSession,
    cpn: str,
    reports_root: str | Path | None = None,
) -> CompareResult:
    """Сверка по выбранной колонке CPN и сохранение отчётов."""
    part_columns = list_cpn_columns(bom)
    if not part_columns:
        raise RuntimeError("Нет колонок партномеров с отметками X")
    if cpn not in part_columns:
        raise ValueError(f"Колонка CPN не найдена: {cpn}. Доступны: {part_columns}")

    root = Path(reports_root) if reports_root else default_reports_root()
    excel_rows = collect_excel_rows(bom.df, bom.schema, cpn)
    result = run_comparison(excel_rows, tcl.tcl_data, tcl.deleted, bom.schema["wire"])

    report_text = build_report_text(
        tcl.file_name,
        cpn,
        len(excel_rows),
        tcl.tcl_data,
        tcl.tcl_all,
        tcl.deleted,
        result["perfect"],
        result["errors"],
        result["missing"],
    )
    success_text = build_success_text(
        tcl.file_name, cpn, result["perfect"], result["successes"]
    )
    tcl_stem = os.path.splitext(tcl.file_name)[0]
    report_path, success_path = save_reports(
        root, cpn, tcl_stem, report_text, success_text
    )
    return CompareResult(
        cpn=cpn,
        perfect=result["perfect"],
        errors=result["errors"],
        missing=result["missing"],
        successes=result["successes"],
        excel_count=len(excel_rows),
        report_path=report_path,
        success_path=success_path,
        report_text=report_text,
        success_text=success_text,
    )
