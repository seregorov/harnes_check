"""Парсер TCL/TSL."""
from __future__ import annotations

import re
from collections import defaultdict


DELETED_PATTERNS = [
    r";\s*([\w\d]+)-([A-Z]+)\s+Deleted",
    r";\s*DELETE\s*\(\s*(\S+)\s*-\s*\S+\s*;",
    r"//\s*Wire\s+(\S+)\s+Deleted",
    r"^\s*DELETE\s*\(\s*[\'\"]?([\w\d]+)",
    r"^\s*DELETE\s+([\w\d]+)",
]


def _looks_like_cavity(cav: str) -> bool:
    cav = cav.strip().upper()
    if not cav:
        return False
    if cav.isdigit():
        return True
    # Диалект с десятичной полостью: 22.35, 8.41, 14.1
    if re.match(r"^\d+\.\d+$", cav):
        return True
    return bool(re.match(r"^[A-Z0-9]{1,6}$", cav))


def classify_address(raw: str) -> dict:
    addr = raw.strip().strip("\"'")
    # Tech: хвост "+" (80/9+) или twin-DP в диалекте "65_2+/22.36".
    # НЕ трогаем имена вроде D+/1 — там "+" часть разъёма, не tech-маркер.
    is_technical = False
    clean_addr = addr
    if clean_addr.endswith("+"):
        is_technical = True
        clean_addr = clean_addr.rstrip("+")
    elif "/" in clean_addr:
        left, right = clean_addr.split("/", 1)
        if left.endswith("+"):
            stem = left.rstrip("+")
            cav_part = right.strip()
            if "_" in stem or re.match(r"^\d+\.\d+$", cav_part):
                is_technical = True
                clean_addr = f"{stem}/{right}"

    if clean_addr.startswith(":"):
        val = clean_addr[1:]
        return {
            "raw": addr,
            "clean": val,
            "type": "named",
            "is_technical": is_technical,
            "dp": None,
            "cav": None,
            "value": val,
        }
    # DP/cavity: "80/9", "3|203/15", "65_2/22.35" или только "_": "11B_6"
    sep = "/" if "/" in clean_addr else ("_" if "_" in clean_addr else None)
    if sep:
        dp, cav = (clean_addr.split(sep, 1) + [""])[:2]
        dp, cav = dp.strip(), cav.strip()
        if _looks_like_cavity(cav):
            return {
                "raw": addr,
                "clean": clean_addr,
                "type": "numeric",
                "is_technical": is_technical,
                "dp": dp,
                "cav": cav,
                "value": None,
            }
    return {
        "raw": addr,
        "clean": clean_addr.lstrip(":"),
        "type": "named",
        "is_technical": is_technical,
        "dp": None,
        "cav": None,
        "value": clean_addr.lstrip(":"),
    }


def universal_parser(text: str) -> dict:
    text = text.strip().rstrip(";")
    if text.startswith(("//", ";", "{", "}")):
        return {"type": "COMMENT", "raw": text}

    result = {
        "type": "UNSUPPORTED",
        "raw": text,
        "wire": None,
        "color": None,
        "addresses": [],
    }

    bracket_match = re.search(r"\((.*)\)", text)
    if not bracket_match:
        return result

    content = bracket_match.group(1).strip()
    content = re.sub(r"\s*/\s*", "/", content)
    content = re.sub(r"\s*\|\s*", "|", content)
    content = re.sub(r"\s*,\s*", ",", content)

    def parse_addresses(parts_list):
        for addr in parts_list:
            if not addr or not str(addr).strip():
                continue
            result["addresses"].append(classify_address(str(addr)))

    if " - " in content and ";" in content:
        parts = content.split(";", 1)
        if " - " in parts[0]:
            w, c = parts[0].strip().split(" - ", 1)
            result["wire"], result["color"] = w.strip(), c.strip().upper()
        if len(parts) >= 2:
            parse_addresses([a.strip() for a in parts[1].split(",") if a.strip()])

    if not result["wire"] and ";" in content:
        parts = content.split(";", 1)
        wc_match = re.match(
            r"^([\w\d]+)-([A-Z]{2,}(?:[/-][A-Z]{2,})*)$",
            parts[0].strip(),
            re.IGNORECASE,
        )
        if wc_match:
            result["wire"] = wc_match.group(1)
            result["color"] = wc_match.group(2).upper().replace("/", "-")
            if len(parts) >= 2:
                parse_addresses([a.strip() for a in parts[1].split(",") if a.strip()])

    if not result["wire"] and (
        "TestConnection" in text or ("Connection" in text and "'" in content)
    ):
        content_clean = re.sub(r"[\'\"]", "", content)
        sep = "," if "," in content_clean else (";" if ";" in content_clean else ",")
        parts = [p.strip() for p in content_clean.split(sep) if p.strip()]
        if parts:
            if "/" in parts[0]:
                w, c = parts[0].split("/", 1)
                result["wire"] = w.strip()
                result["color"] = c.strip().upper().replace("/", "-")
            else:
                result["wire"] = parts[0].strip()
            for part in parts[1:]:
                result["addresses"].append(classify_address(part))

    result["type"] = "CONNECTION" if result["wire"] else "UNSUPPORTED"
    return result


def parse_tcl_file(tcl_path: str):
    """Возвращает (tcl_data: dict[wire→list[conn]], tcl_all, deleted:set)."""
    tcl_data = defaultdict(list)
    tcl_all = 0
    deleted = set()
    with open(tcl_path, "r", encoding="utf-8", errors="ignore") as f:
        for ln, line in enumerate(f, 1):
            ls = line.strip()
            for pat in DELETED_PATTERNS:
                m = re.search(pat, ls, re.IGNORECASE)
                if m:
                    deleted.add(m.group(1).replace(" ", ""))
                    break
            if not ls:
                continue
            res = universal_parser(ls)
            if res.get("type") == "CONNECTION" and res.get("wire"):
                tcl_all += 1
                res["line_num"] = ln
                tcl_data[res["wire"]].append(res)
    return tcl_data, tcl_all, deleted
