"""Harness check — сверка BOM Excel и TCL/TSL (offline, baseline Colab 5.2.2)."""

__version__ = "5.2.2"

from harness_check.colors import normalize_color
from harness_check.excel.schema import load_bom_from_bytes, make_work_frame, resolve_schema
from harness_check.tcl.parser import parse_tcl_file
from harness_check.compare.wire import (
    collect_excel_rows,
    match_excel_to_tcl,
    run_comparison,
)
from harness_check.report.formatters import (
    build_report_text,
    build_success_text,
    format_error_block,
    format_missing_block,
    format_success_block,
)
from harness_check.utils import is_x_marked

__all__ = [
    "__version__",
    "normalize_color",
    "load_bom_from_bytes",
    "make_work_frame",
    "resolve_schema",
    "parse_tcl_file",
    "collect_excel_rows",
    "match_excel_to_tcl",
    "run_comparison",
    "build_report_text",
    "build_success_text",
    "format_error_block",
    "format_missing_block",
    "format_success_block",
    "is_x_marked",
]
