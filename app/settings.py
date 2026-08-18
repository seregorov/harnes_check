"""Настройки inbox (IMAP). Секреты только в `.env`."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_IMAP_FOLDER = "INBOX/&BCIENQRBBEIEHwRABD4EMwRABDAEPAQ8BEs-"
DEFAULT_IMAP_SERVER = "imap.mail.ru"


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def resolve_env_path(root: Path | None = None) -> Path:
    """Локальный `.env`, иначе `../mail_parser/.env`."""
    base = root if root is not None else project_root()
    local = base / ".env"
    if local.exists():
        return local
    sibling = base.parent / "mail_parser" / ".env"
    if sibling.exists():
        return sibling
    return local


def inbox_root(root: Path | None = None) -> Path:
    base = root if root is not None else project_root()
    return base / "проекты" / "_inbox"


@dataclass(frozen=True)
class InboxSettings:
    email_addr: str
    app_password: str
    folder_name: str
    imap_server: str = DEFAULT_IMAP_SERVER
    fetch_timeout: int = 120
    project_root: Path = Path()


def load_inbox_settings(root: Path | None = None) -> InboxSettings:
    from dotenv import load_dotenv

    base = root if root is not None else project_root()
    load_dotenv(resolve_env_path(base))
    return InboxSettings(
        email_addr=(os.getenv("MAILRU_EMAIL") or "").strip(),
        app_password=(os.getenv("MAILRU_APP_PASSWORD") or "").strip(),
        folder_name=(os.getenv("IMAP_FOLDER") or DEFAULT_IMAP_FOLDER).strip(),
        imap_server=(os.getenv("IMAP_SERVER") or DEFAULT_IMAP_SERVER).strip(),
        project_root=base,
    )
