"""RFC822-фикстуры писем «База тест-программ» для inbox."""
from __future__ import annotations

from email.message import EmailMessage


def make_order_rfc822(
    ordid: str = "6089",
    filename: str = "8450088830--A.tsl",
    payload: bytes = b"TSL-FAKE",
    extra_filename: str | None = None,
    extra_payload: bytes = b"EXTRA",
) -> bytes:
    msg = EmailMessage()
    msg["From"] = "notify@example.com"
    msg["To"] = "user@example.com"
    msg["Subject"] = f"База тест-программ. Обновление статуса в заказе № {ordid}"
    msg["Date"] = "Mon, 13 Jul 2026 10:00:00 +0300"
    msg.set_content(
        "Уведомляю вас о том, что у заявки № 100 новый статус - «Выдана на сборку».\n"
        f"Описание заказа № {ordid} :\n"
        "- Заказчик: YamZ;\n"
        "- Тип тест-программы: Основная тест-программа;\n"
    )
    msg.add_attachment(
        payload,
        maintype="application",
        subtype="octet-stream",
        filename=filename,
    )
    if extra_filename:
        msg.add_attachment(
            extra_payload,
            maintype="application",
            subtype="octet-stream",
            filename=extra_filename,
        )
    return msg.as_bytes()


def make_unrelated_rfc822() -> bytes:
    msg = EmailMessage()
    msg["From"] = "notify@example.com"
    msg["Subject"] = "База тест-программ. Обновление статуса в заказе № 1111"
    msg["Date"] = "Mon, 13 Jul 2026 11:00:00 +0300"
    msg.set_content("Описание заказа № 1111 :\n- Заказчик: Other;\n")
    msg.add_attachment(
        b"NOPE",
        maintype="application",
        subtype="octet-stream",
        filename="other.tsl",
    )
    return msg.as_bytes()
