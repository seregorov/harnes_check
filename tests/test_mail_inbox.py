"""Тесты inbox: матч OrdID, вложения RFC822, сохранение. Без живого IMAP."""
from __future__ import annotations

import sys
from email import message_from_bytes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from app.mail_inbox import (
    InboxError,
    dest_dir_for_order,
    extract_zip,
    iter_attachments,
    matches_order,
    message_matches_order,
    normalize_ordid,
    parse_and_filter,
    parse_inbox_message,
    sanitize_filename,
    save_attachments,
    unique_save_path,
)
from app.settings import inbox_root, resolve_env_path
from tests.fixtures.inbox_rfc822 import make_order_rfc822, make_unrelated_rfc822


def test_normalize_ordid_digits_only():
    assert normalize_ordid("  6089  ") == "6089"
    assert normalize_ordid("№6089") == "6089"
    with pytest.raises(InboxError):
        normalize_ordid("abc")


def test_matches_order_subject_forms():
    assert matches_order("Обновление статуса в заказе № 6089", "6089")
    assert matches_order("Описание заказа № 6089 :", "6089")
    assert matches_order("заказ №6089", "6089")
    assert not matches_order("Обновление статуса в заказе № 6088", "6089")
    assert not matches_order("заказ № 60890", "6089")
    assert not matches_order("заявка № 6089 новый статус", "6089")


def test_parse_rfc822_lists_attachments_and_matches():
    raw = make_order_rfc822()
    parsed = parse_and_filter(raw, "6089", msg_id="1")
    assert parsed is not None
    assert "6089" in parsed.subject
    assert parsed.attachments[0].filename == "8450088830--A.tsl"
    assert parsed.attachments[0].payload == b"TSL-FAKE"


def test_parse_rfc822_rejects_other_order():
    raw = make_unrelated_rfc822()
    assert parse_and_filter(raw, "6089") is None
    msg = message_from_bytes(raw)
    assert message_matches_order(msg, "1111")
    names = [name for name, _ in iter_attachments(msg)]
    assert names == ["other.tsl"]


def test_save_attachments_and_collision(tmp_path: Path):
    raw = make_order_rfc822(
        filename="prog.tsl",
        extra_filename="notes.txt",
        extra_payload=b"hello",
    )
    parsed = parse_inbox_message(raw)
    saved = save_attachments(parsed.attachments, tmp_path)
    assert {p.name for p in saved.saved} == {"prog.tsl", "notes.txt"}
    assert (tmp_path / "prog.tsl").read_bytes() == b"TSL-FAKE"
    assert (tmp_path / "notes.txt").read_bytes() == b"hello"

    again = save_attachments(parsed.attachments, tmp_path, names=["prog.tsl"])
    assert again.saved[0].name == "prog (1).tsl"
    assert unique_save_path(tmp_path, "prog.tsl").name == "prog (2).tsl"


def test_save_zip_auto_extracts(tmp_path: Path):
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("inner/prog.tsl", b"TSL-INSIDE")
        zf.writestr("readme.txt", b"hi")
    raw = make_order_rfc822(filename="kit.zip", payload=buf.getvalue())
    parsed = parse_inbox_message(raw)
    result = save_attachments(parsed.attachments, tmp_path)
    assert result.saved[0].name == "kit.zip"
    names = {p.name for p in result.extracted}
    assert names == {"prog.tsl", "readme.txt"}
    assert (tmp_path / "kit" / "inner" / "prog.tsl").read_bytes() == b"TSL-INSIDE"
    assert (tmp_path / "kit.zip").exists()


def test_extract_zip_blocks_slip(tmp_path: Path):
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../evil.tsl", b"NOPE")
        zf.writestr("ok.tsl", b"OK")
    zip_path = tmp_path / "trap.zip"
    zip_path.write_bytes(buf.getvalue())
    extracted = extract_zip(zip_path, tmp_path)
    assert (tmp_path / "trap" / "ok.tsl").read_bytes() == b"OK"
    assert not (tmp_path / "evil.tsl").exists()
    assert all("evil" not in str(p) for p in extracted)


def test_bad_zip_kept_without_crash(tmp_path: Path):
    raw = make_order_rfc822(filename="broken.zip", payload=b"not-a-zip")
    parsed = parse_inbox_message(raw)
    result = save_attachments(parsed.attachments, tmp_path)
    assert result.saved[0].name == "broken.zip"
    assert result.extracted == []
    assert result.unzip_errors
    assert (tmp_path / "broken.zip").read_bytes() == b"not-a-zip"


def test_sanitize_filename_strips_path():
    assert sanitize_filename(r"..\..\evil.tsl") == "evil.tsl"
    assert sanitize_filename("a<b>.tsl") == "a_b_.tsl"


def test_dest_dir_for_order(tmp_path: Path):
    dest = dest_dir_for_order("6089", tmp_path)
    assert dest == inbox_root(tmp_path) / "6089"
    assert dest == tmp_path / "проекты" / "_inbox" / "6089"


def test_resolve_env_path_prefers_local(tmp_path: Path):
    project = tmp_path / "harness_check_offline"
    project.mkdir()
    local = project / ".env"
    local.write_text("MAILRU_EMAIL=local@example.com\n", encoding="utf-8")
    sibling = tmp_path / "mail_parser"
    sibling.mkdir()
    (sibling / ".env").write_text("MAILRU_EMAIL=other@example.com\n", encoding="utf-8")
    assert resolve_env_path(project) == local


def test_resolve_env_path_fallback_mail_parser(tmp_path: Path):
    project = tmp_path / "harness_check_offline"
    project.mkdir()
    sibling = tmp_path / "mail_parser"
    sibling.mkdir()
    env = sibling / ".env"
    env.write_text("MAILRU_EMAIL=from-parser@example.com\n", encoding="utf-8")
    assert resolve_env_path(project) == env


def test_connect_imap_requires_credentials():
    from app.mail_inbox import connect_imap
    from app.settings import InboxSettings

    with pytest.raises(InboxError, match="MAILRU_EMAIL"):
        connect_imap(
            InboxSettings(email_addr="", app_password="", folder_name="INBOX")
        )


def test_load_inbox_settings_from_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.settings import load_inbox_settings

    (tmp_path / ".env").write_text(
        "MAILRU_EMAIL=a@b.c\nMAILRU_APP_PASSWORD=secret\nIMAP_FOLDER=INBOX\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("MAILRU_EMAIL", raising=False)
    monkeypatch.delenv("MAILRU_APP_PASSWORD", raising=False)
    monkeypatch.delenv("IMAP_FOLDER", raising=False)
    cfg = load_inbox_settings(tmp_path)
    assert cfg.email_addr == "a@b.c"
    assert cfg.app_password == "secret"
    assert cfg.folder_name == "INBOX"
