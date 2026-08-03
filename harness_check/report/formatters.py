"""Форматирование отчётов (визуал сохранён)."""
from __future__ import annotations

import os


def format_success_block(wire, excel_row, tcl_row, used_indices, wire_col_name):
    lines = [
        f"✅ УСПЕХ: провод {wire}",
        "",
        "   📊 EXCEL:",
        f"      {wire_col_name}: {wire}",
        f"      Color: {excel_row['color']}",
        f"      From: {excel_row['from_item']} / {excel_row['from_cavity']}",
        f"      To:   {excel_row['to_item']} / {excel_row['to_cavity']}",
        "",
        f"   📋 TCL:  {tcl_row.get('raw', '').strip()}",
        "",
        "   🔍 ИСПОЛЬЗОВАНЫ:",
    ]
    for info in used_indices:
        lines.append(f"      {info}")
    return "\n".join(lines)


def format_error_block(wire, excel_row, tcl_row, reason, used_indices, wire_col_name):
    lines = [
        f"🔴 ОШИБКА: провод {wire}",
        "",
        "   📊 EXCEL:",
        f"      {wire_col_name}: {wire}",
        f"      Color: {excel_row['color']}",
        f"      From: {excel_row['from_item']} / {excel_row['from_cavity']}",
        f"      To:   {excel_row['to_item']} / {excel_row['to_cavity']}",
        "",
        f"   📋 TCL:  {tcl_row.get('raw', '').strip() if tcl_row else '(нет данных)'}",
        "",
        f"   🔍 ПРИЧИНА: {reason}",
    ]
    if used_indices:
        lines.extend(["", "   🔍 ИСПОЛЬЗОВАНЫ:"])
        for info in used_indices:
            lines.append(f"      {info}")
    return "\n".join(lines)


def format_missing_block(wire, excel_row, wire_col_name, is_deleted=False):
    status = "🗑️ УДАЛЁН" if is_deleted else "❌ НЕТ В TCL"
    lines = [
        f"{status}: провод {wire}",
        "",
        "   📊 EXCEL:",
        f"      {wire_col_name}: {wire}",
        f"      Color: {excel_row['color']}",
        f"      From: {excel_row['from_item']} / {excel_row['from_cavity']}",
        f"      To:   {excel_row['to_item']} / {excel_row['to_cavity']}",
        "",
    ]
    lines.append(
        "   📋 TCL:  (провод удалён согласно комментарию)"
        if is_deleted
        else "   📋 TCL:  (провод отсутствует в TCL)"
    )
    return "\n".join(lines)


def build_report_text(
    tcl_file: str,
    target_column: str,
    excel_count: int,
    tcl_data,
    tcl_all: int,
    deleted,
    perfect: int,
    errors: list,
    missing: list,
) -> str:
    report_lines = [
        "=" * 80,
        f"ОТЧЕТ ПО ПРОВЕРКЕ: {os.path.basename(tcl_file)}",
        "=" * 80,
        f"Колонка проверки: '{target_column}'",
        f"Всего проводов с X в Excel: {excel_count}",
        f"Уникальных проводов в TCL: {len(tcl_data)}",
        f"Всего соединений в TCL: {tcl_all}",
        f"Удалённых проводов: {len(deleted)}",
        "",
        f"✅ ПОЛНОСТЬЮ СОВПАДАЕТ: {perfect}",
        f"🔴 ОШИБОК: {len(errors)}",
        f"❌ НЕТ В TCL: {len(missing)}",
        "",
    ]
    if errors:
        report_lines.extend(["=" * 80, "🔴 ОШИБКИ:", "=" * 80, ""])
        for err in errors:
            report_lines.extend([err, ""])
    if missing:
        report_lines.extend(["=" * 80, "❌ НЕТ В TCL / УДАЛЕНЫ:", "=" * 80, ""])
        for miss in missing:
            report_lines.extend([miss, ""])
    report_lines.extend(["=" * 80, "✅ ОТЧЕТ ЗАВЕРШЕН", "=" * 80])
    return "\n".join(report_lines)


def build_success_text(
    tcl_file: str,
    target_column: str,
    perfect: int,
    successes: list,
) -> str:
    success_lines = [
        "=" * 80,
        f"✅ УСПЕШНЫЕ СОЕДИНЕНИЯ: {os.path.basename(tcl_file)}",
        "=" * 80,
        f"Колонка проверки: '{target_column}'",
        f"Всего успешных: {perfect}",
        "",
    ]
    for block in successes:
        success_lines.extend([block, ""])
    success_lines.extend(
        ["=" * 80, f"✅ Всего успешных соединений: {perfect}", "=" * 80]
    )
    return "\n".join(success_lines)
