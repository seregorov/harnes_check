"""Сохранение отчётов локально."""
from __future__ import annotations

import re
from pathlib import Path


def default_reports_root() -> Path:
    """Папка reports рядом с корнем проекта (родитель пакета harness_check)."""
    return Path(__file__).resolve().parents[2] / "reports"


def sanitize_folder_name(name: str) -> str:
    """Имя папки CPN: убирает символы, недопустимые в путях."""
    s = str(name).strip()
    if not s:
        return "UNKNOWN_CPN"
    s = re.sub(r'[<>:"/\\|?*]', "_", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s or "UNKNOWN_CPN"


def save_reports(
    reports_root: str | Path,
    cpn: str,
    tcl_stem: str,
    report_text: str,
    success_text: str,
) -> tuple[Path, Path]:
    """
    Пишет report/success в <reports_root>/<CPN>/.
    Папки создаются при отсутствии (exist_ok=True).
    """
    root = Path(reports_root) if reports_root else default_reports_root()
    cpn_dir = root / sanitize_folder_name(cpn)
    cpn_dir.mkdir(parents=True, exist_ok=True)

    report_path = cpn_dir / f"report_{tcl_stem}.txt"
    success_path = cpn_dir / f"success_{tcl_stem}.txt"
    report_path.write_text(report_text, encoding="utf-8")
    success_path.write_text(success_text, encoding="utf-8")
    return report_path, success_path
