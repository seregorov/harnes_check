# Лог изменений — harness_check_offline

**Назначение:** журнал того, что **уже сделано** (версии, даты, факты релиза).  
Планы и очередь доработок — только в [`AI Docs/Roadmap.md`](AI%20Docs/Roadmap.md). Сюда планы не писать.

Baseline логики: Colab `tcl_excel` **5.2.2** (2026-07-25).

## 5.2.2-offline.3 — 2026-08-18

- Inbox: после скачивания `.zip` автоматически распаковывается в `проекты/_inbox/<OrdID>/<имя_архива>/` (сам архив остаётся; zip-slip отсекается)
- `.rar` / `.7z` не распаковываются

## 5.2.2-offline.2 — 2026-08-18

- GUI: кнопка «Найти программу…» — поиск писем Mail.ru по OrdID и скачивание вложений в `проекты/_inbox/<OrdID>/`
- IMAP только чтение (`EXAMINE` + `BODY.PEEK[]`), письма не помечаются `\Seen`
- Настройки: `.env` (`MAILRU_EMAIL`, `MAILRU_APP_PASSWORD`, `IMAP_FOLDER`); fallback на `../mail_parser/.env`
- Юнит-тесты inbox на RFC822-фикстуре (без живого IMAP)

## 5.2.2-offline.1 — 2026-08-03

- Новый проект `harness_check_offline` (отдельно от Colab/Drive)
- Пакет ядра `harness_check` — перенос `excel/`, `tcl/`, `compare/`, `colors`, `utils`, `report/formatters` из v5.2.2
- Без `colab_app.py` и `google.colab`
- `save_reports()` пишет в локальный `reports/<CPN>/`
- `app/pipeline.py`: `load_bom` / `load_tcl` / `list_cpn_columns` / `compare`
- Tkinter GUI: выбор BOM/TCL, режим 1|2, combobox CPN, сверка, открытие папки отчётов
- Smoke-тесты парсера и цветов; golden e2e на синтетических фикстурах
- Lean AI Docs (`AI Docs/`: README, data_structures, features/core_logic, Roadmap) + Cursor rule `.cursor/rules/ai-docs.mdc`
- Roadmap очищен: убраны спекулятивные этапы 1–8; очередь пустая до явных задач пользователя

Очередь доработок (сейчас пусто): [`AI Docs/Roadmap.md`](AI%20Docs/Roadmap.md).
