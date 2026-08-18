"""Поиск писем по OrdID и сохранение вложений. IMAP только чтение (без \\Seen)."""
from __future__ import annotations

import imaplib
import re
import zipfile
from dataclasses import dataclass, field
from email import message_from_bytes
from email.header import decode_header
from email.message import Message
from email.utils import parsedate_to_datetime
from pathlib import Path

from app.settings import InboxSettings, inbox_root, load_inbox_settings

_WIN_BAD_CHARS = re.compile(r'[<>:"/\\|?*]')
_ORDER_RE_TMPL = r"заказ[аеу]?\s*№\s*{ordid}(?!\d)"


class InboxError(Exception):
    """Ошибка inbox, безопасная для показа в GUI."""


@dataclass
class AttachmentInfo:
    filename: str
    payload: bytes


@dataclass
class InboxMessage:
    msg_id: str
    subject: str
    date: str
    from_addr: str
    attachments: list[AttachmentInfo] = field(default_factory=list)


@dataclass
class SaveResult:
    saved: list[Path]
    extracted: list[Path] = field(default_factory=list)
    unzip_errors: list[str] = field(default_factory=list)


def normalize_ordid(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        raise InboxError("Укажите номер заказа (цифры OrdID)")
    return digits


def decode_mime(value: str | bytes | None) -> str:
    if not value:
        return ""
    if isinstance(value, bytes):
        try:
            value = value.decode("utf-8", errors="replace")
        except Exception:
            value = value.decode("latin-1", errors="replace")
    parts = decode_header(str(value))
    result: list[str] = []
    for part, enc in parts:
        if isinstance(part, bytes):
            try:
                result.append(part.decode(enc or "utf-8", errors="replace"))
            except (LookupError, TypeError):
                result.append(part.decode("utf-8", errors="replace"))
        else:
            result.append(str(part))
    return "".join(result).strip()


def matches_order(text: str, ordid: str) -> bool:
    """Тема/тело содержит «заказ № {OrdID}» (заказ / заказа / заказе)."""
    oid = normalize_ordid(ordid)
    pattern = _ORDER_RE_TMPL.format(ordid=re.escape(oid))
    return re.search(pattern, text or "", flags=re.IGNORECASE) is not None


def get_plain_body(msg: Message) -> str:
    body = ""

    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        payload = part.get_payload(decode=True)
        if not payload:
            continue
        charset = part.get_content_charset() or "utf-8"
        try:
            text = payload.decode(charset, errors="replace")
        except LookupError:
            text = payload.decode("utf-8", errors="replace")
        if ctype == "text/plain":
            return text
        if not body:
            body = re.sub(r"<[^>]+>", " ", text)
    return body


def message_matches_order(msg: Message, ordid: str) -> bool:
    subject = decode_mime(msg.get("Subject", ""))
    body = get_plain_body(msg)
    return matches_order(f"{subject}\n{body}", ordid)


def sanitize_filename(name: str) -> str:
    base = Path(name.replace("\\", "/")).name.strip() or "attachment.bin"
    cleaned = _WIN_BAD_CHARS.sub("_", base).strip(" .")
    return cleaned or "attachment.bin"


def unique_save_path(directory: Path, filename: str) -> Path:
    safe = sanitize_filename(filename)
    dest = directory / safe
    if not dest.exists():
        return dest
    stem = dest.stem
    suffix = dest.suffix
    n = 1
    while True:
        candidate = directory / f"{stem} ({n}){suffix}"
        if not candidate.exists():
            return candidate
        n += 1


def _zip_entry_name(info: zipfile.ZipInfo) -> str:
    name = info.filename.replace("\\", "/")
    if info.flag_bits & 0x800:
        return name
    try:
        return name.encode("cp437").decode("cp866")
    except UnicodeError:
        return name


def extract_zip(zip_path: Path, dest_parent: Path | None = None) -> list[Path]:
    """Распаковать zip в соседнюю папку `<stem>/`. Защита от zip-slip."""
    if not zipfile.is_zipfile(zip_path):
        raise zipfile.BadZipFile(f"Не zip: {zip_path.name}")
    parent = dest_parent if dest_parent is not None else zip_path.parent
    out_dir = unique_save_path(parent, zip_path.stem)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = out_dir.resolve()
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            name = _zip_entry_name(info).strip()
            if not name or name.endswith("/"):
                continue
            parts = [p for p in Path(name).parts if p not in ("", ".")]
            if not parts or any(p == ".." for p in parts):
                continue
            target = (out_dir.joinpath(*parts)).resolve()
            if not target.is_relative_to(dest_resolved):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src:
                target.write_bytes(src.read())
            extracted.append(target)
    return extracted


def maybe_unzip(path: Path) -> tuple[list[Path], str | None]:
    if path.suffix.lower() != ".zip":
        return [], None
    try:
        return extract_zip(path), None
    except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
        return [], f"{path.name}: не распакован ({exc})"


def iter_attachments(msg: Message) -> list[tuple[str, bytes]]:
    found: list[tuple[str, bytes]] = []
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        filename = part.get_filename()
        disposition = (part.get_content_disposition() or "").lower()
        if not filename and disposition != "attachment":
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        name = decode_mime(filename) if filename else "attachment.bin"
        found.append((sanitize_filename(name), bytes(payload)))
    return found


def parse_inbox_message(raw: bytes, msg_id: str = "") -> InboxMessage:
    msg = message_from_bytes(raw)
    date_raw = msg.get("Date", "")
    date_str = decode_mime(date_raw)
    try:
        date_str = parsedate_to_datetime(date_raw).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OverflowError):
        pass
    attachments = [
        AttachmentInfo(filename=name, payload=payload)
        for name, payload in iter_attachments(msg)
    ]
    return InboxMessage(
        msg_id=msg_id,
        subject=decode_mime(msg.get("Subject", "")),
        date=date_str,
        from_addr=decode_mime(msg.get("From", "")),
        attachments=attachments,
    )


def save_attachments(
    items: list[AttachmentInfo],
    dest_dir: Path,
    names: list[str] | None = None,
) -> SaveResult:
    dest_dir.mkdir(parents=True, exist_ok=True)
    wanted = set(names) if names is not None else None
    saved: list[Path] = []
    extracted: list[Path] = []
    unzip_errors: list[str] = []
    for item in items:
        if wanted is not None and item.filename not in wanted:
            continue
        path = unique_save_path(dest_dir, item.filename)
        path.write_bytes(item.payload)
        saved.append(path)
        unzipped, err = maybe_unzip(path)
        extracted.extend(unzipped)
        if err:
            unzip_errors.append(err)
    return SaveResult(saved=saved, extracted=extracted, unzip_errors=unzip_errors)


def dest_dir_for_order(ordid: str, root: Path | None = None) -> Path:
    return inbox_root(root) / normalize_ordid(ordid)


def parse_and_filter(raw: bytes, ordid: str, msg_id: str = "") -> InboxMessage | None:
    msg = message_from_bytes(raw)
    if not message_matches_order(msg, ordid):
        return None
    parsed = parse_inbox_message(raw, msg_id=msg_id)
    return parsed


def _rfc822_from_fetch(data) -> bytes:
    if not data:
        raise InboxError("Пустой ответ IMAP fetch")
    for item in data:
        if isinstance(item, tuple) and len(item) >= 2 and isinstance(item[1], (bytes, bytearray)):
            return bytes(item[1])
    raise InboxError("Не удалось прочитать тело письма")


def connect_imap(settings: InboxSettings) -> imaplib.IMAP4_SSL:
    if not settings.email_addr or not settings.app_password:
        raise InboxError(
            "Не заданы MAILRU_EMAIL / MAILRU_APP_PASSWORD в .env "
            "(см. .env.example)"
        )
    try:
        mail = imaplib.IMAP4_SSL(settings.imap_server, timeout=settings.fetch_timeout)
        mail.login(settings.email_addr, settings.app_password)
        if mail.socket():
            mail.socket().settimeout(settings.fetch_timeout)
        # readonly=True → EXAMINE, без смены флагов
        status, _ = mail.select(settings.folder_name, readonly=True)
        if status != "OK":
            status, _ = mail.select("INBOX", readonly=True)
            if status != "OK":
                raise InboxError("Не удалось открыть папку IMAP (INBOX)")
        return mail
    except InboxError:
        raise
    except Exception as exc:
        raise InboxError(f"Ошибка подключения к почте: {exc}") from exc


def close_imap(mail: imaplib.IMAP4_SSL | None) -> None:
    if mail is None:
        return
    for action in (mail.close, mail.logout):
        try:
            action()
        except Exception:
            pass


def search_order_messages(
    ordid: str,
    settings: InboxSettings | None = None,
    limit: int = 50,
) -> list[InboxMessage]:
    oid = normalize_ordid(ordid)
    cfg = settings or load_inbox_settings()
    mail = connect_imap(cfg)
    try:
        status, data = mail.search(None, f'(TEXT "{oid}")')
        if status != "OK":
            raise InboxError("Поиск писем на сервере не удался")
        ids = data[0].split() if data and data[0] else []
        ids = list(reversed(ids))[:limit]
        found: list[InboxMessage] = []
        for msg_id in ids:
            try:
                fetch_status, fetch_data = mail.fetch(msg_id, "(BODY.PEEK[])")
            except Exception as exc:
                raise InboxError(f"Ошибка чтения письма: {exc}") from exc
            if fetch_status != "OK":
                continue
            raw = _rfc822_from_fetch(fetch_data)
            parsed = parse_and_filter(raw, oid, msg_id=msg_id.decode("ascii", errors="replace"))
            if parsed is not None:
                found.append(parsed)
        return found
    except InboxError:
        raise
    except Exception as exc:
        raise InboxError(f"Ошибка поиска писем: {exc}") from exc
    finally:
        close_imap(mail)
