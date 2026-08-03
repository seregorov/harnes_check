"""Сверка проводов Excel ↔ TCL."""
from __future__ import annotations

from harness_check.colors import normalize_color
from harness_check.utils import (
    clean_cavity,
    clean_wire_id,
    extract_index,
    is_x_marked,
    normalize_name,
    parse_composite_index,
    safe_str,
)


def check_wire(excel_row, tcl_addresses, debug: bool = False):
    from_full = excel_row["from_item"].strip().upper()
    from_cav = excel_row["from_cavity"]
    to_full = excel_row["to_item"].strip().upper()
    to_cav = excel_row["to_cavity"]

    from_norm = normalize_name(from_full)
    to_norm = normalize_name(to_full)
    from_idx = extract_index(from_full)
    to_idx = extract_index(to_full)

    remaining = list(tcl_addresses)
    used_indices = []

    for i, addr in enumerate(remaining):
        if addr.get("is_technical", False):
            continue
        if addr["type"] == "numeric":
            tcl_indices = parse_composite_index(addr["dp"])
            if (
                from_idx
                and str(from_idx) in tcl_indices
                and from_cav == (addr["cav"] or "").upper()
            ):
                used_indices.append(f"From: {addr['raw']}")
                if debug:
                    print(f"  [MATCH FROM by index] {from_idx}/{from_cav} → {addr['raw']}")
                remaining.pop(i)
                break
        elif addr["type"] == "named":
            if from_norm == normalize_name(addr["value"]):
                used_indices.append(f"From: {addr['raw']}")
                if debug:
                    print(f"  [MATCH FROM by name] {from_norm} → {addr['raw']}")
                remaining.pop(i)
                break
    else:
        return False, f"FROM не найден: {from_full}", used_indices

    for i, addr in enumerate(remaining):
        if addr.get("is_technical", False):
            continue
        if addr["type"] == "named":
            if to_norm == normalize_name(addr["value"]):
                used_indices.append(f"To: {addr['raw']}")
                if debug:
                    print(f"  [MATCH TO by name] {to_norm} → {addr['raw']}")
                break
        elif addr["type"] == "numeric":
            if (
                to_idx
                and str(to_idx) in parse_composite_index(addr["dp"])
                and to_cav == (addr["cav"] or "").upper()
            ):
                used_indices.append(f"To: {addr['raw']}")
                if debug:
                    print(f"  [MATCH TO by index] {to_idx}/{to_cav} → {addr['raw']}")
                break
    else:
        return False, f"TO не найден: {to_full}", used_indices

    return True, "OK", used_indices


def match_excel_to_tcl(excel_row, candidates):
    """Среди всех вхождений провода в TCL ищет первое совпадение (цвет+адреса)."""
    ec = normalize_color(excel_row["color"])
    last_addr_fail = None
    last_color_fail = None

    for tr in candidates:
        tc = normalize_color(tr.get("color", ""))
        if ec != tc:
            last_color_fail = (
                tr,
                f"Не совпадает цвет: Excel='{excel_row['color']}'({ec}), "
                f"TCL='{tr.get('color', '')}'({tc})",
            )
            continue
        ok, reason, used = check_wire(excel_row, tr.get("addresses", []))
        if ok:
            return True, tr, used, None
        last_addr_fail = (tr, reason, used)

    if last_addr_fail is not None:
        tr, reason, used = last_addr_fail
        return False, tr, used, reason
    if last_color_fail is not None:
        tr, reason = last_color_fail
        return False, tr, [], reason
    return False, candidates[0], [], "Не совпало ни одно вхождение TCL"


def collect_excel_rows(df, schema: dict, target_column: str) -> list[dict]:
    wire_col = schema["wire"]
    excel_rows = []
    for idx, row in df.iterrows():
        w = clean_wire_id(row[wire_col])
        if not w:
            if is_x_marked(row[target_column]):
                print(
                    f"⚠️ Строка {idx + 2}: В колонке '{target_column}' стоит X, "
                    f"но поле {wire_col} пустое или NaN. Провод пропущен."
                )
            continue
        if is_x_marked(row[target_column]):
            excel_rows.append(
                {
                    "wire": w,
                    "color": safe_str(row[schema["color"]]).upper(),
                    "from_item": safe_str(row[schema["from_item"]]),
                    "from_cavity": clean_cavity(row[schema["from_cavity"]]),
                    "to_item": safe_str(row[schema["to_item"]]),
                    "to_cavity": clean_cavity(row[schema["to_cavity"]]),
                }
            )
    return excel_rows


def run_comparison(excel_rows, tcl_data, deleted, wire_col_name: str):
    """Возвращает dict со списками errors/missing/successes и счётчиком perfect."""
    from harness_check.report.formatters import (
        format_error_block,
        format_missing_block,
        format_success_block,
    )

    errors, missing, successes = [], [], []
    perfect = 0

    for er in excel_rows:
        w = er["wire"]
        if w in deleted:
            missing.append(format_missing_block(w, er, wire_col_name, is_deleted=True))
            continue
        if w not in tcl_data:
            missing.append(format_missing_block(w, er, wire_col_name))
            continue

        ok, tr, used, reason = match_excel_to_tcl(er, tcl_data[w])
        if ok:
            perfect += 1
            successes.append(format_success_block(w, er, tr, used, wire_col_name))
        else:
            errors.append(format_error_block(w, er, tr, reason, used, wire_col_name))

    return {
        "errors": errors,
        "missing": missing,
        "successes": successes,
        "perfect": perfect,
    }
