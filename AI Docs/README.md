# AI Docs — harness_check_offline

Lean-документация текущего состояния проекта **harness_check_offline** (offline GUI-сверка BOM Excel ↔ TCL/TSL) для безопасной доработки агентом и человеком.

Базовая логика соответствует Colab-пакету `tcl_excel` **v5.2.2** (`harness_check.__version__` = `5.2.2`).  
Пользовательский README: [`../README.md`](../README.md).

| Файл | Вопрос | Роль |
|------|--------|------|
| [Roadmap.md](Roadmap.md) | Что **ещё** сделать? | Очередь будущих этапов для агента |
| [`../CHANGELOG.md`](../CHANGELOG.md) | Что **уже** сделали? | История релизов (без планов) |

> Перед любыми правками кода сверяйся с этой папкой.  
> Не меняй поведение, явно запрещённое в [features/core_logic.md](features/core_logic.md) («Ограничения»).  
> Новые фичи — сначала этап в [Roadmap.md](Roadmap.md) (очередь может быть пустой), затем **одна** задача агенту.

---

## Оглавление

| Файл | Содержание |
|------|------------|
| [data_structures.md](data_structures.md) | Mode 1/2, X, schema, TCL, session-объекты, отчёты |
| [features/core_logic.md](features/core_logic.md) | User Story: сверка, DoD, ограничения |
| [Roadmap.md](Roadmap.md) | Очередь доработок (по одной задаче) |
| [`../CHANGELOG.md`](../CHANGELOG.md) | История сделанного |

---

## Слои

```
app/gui.py          — Tkinter UI (выбор файлов, CPN, «Найти программу…»)
app/inbox_dialog.py — диалог поиска писем по OrdID
app/mail_inbox.py   — IMAP чтение + сохранение вложений
app/settings.py     — .env (Mail.ru)
app/pipeline.py     — BomSession / TclSession / compare
harness_check/      — ядро (excel, tcl, compare, colors, utils, report)
```

Инвариант: GUI не содержит логики сверки; pipeline оркестрирует; бизнес-правила только в `harness_check/`.

---

## Поток данных

```
Excel BOM + mode 1|2          TCL/TSL
        │                         │
        ▼                         ▼
load_bom / excel.schema      load_tcl / tcl.parser
        │                         │
        ▼                         ▼
   BomSession                 TclSession
        │                         │
        └──────────┬──────────────┘
                   ▼
            compare(cpn)
                   │
        collect_excel_rows (только X)
                   │
            run_comparison
                   │
     formatters + save_reports
                   │
                   ▼
        reports/<CPN>/report_*.txt
        reports/<CPN>/success_*.txt
```

---

## Священное / свободное

| Трогать только по явной просьбе | Можно менять спокойнее |
|--------------------------------|-------------------------|
| `harness_check/compare/wire.py` (match) | `app/gui.py` |
| `harness_check/colors.py`, `utils.py` (семантика) | `app/pipeline.py` (обёртки без смены контракта) |
| `harness_check/report/formatters.py` + golden-тексты | сообщения об ошибках / UX в GUI; `app/mail_inbox.py`, `app/inbox_dialog.py` |
| `harness_check/excel/schema.py`, `tcl/parser.py` без фикстур/тестов | пути отчётов — только с обновлением тестов и docs |

Любая правка ядра сверки: `python -m pytest tests -q`. Смена текста отчёта — осознанное обновление `tests/fixtures/golden/`.

---

## Какую doc читать при задаче

| Задача | Читать сначала |
|--------|----------------|
| Match / цвета / X / FROM-TO | [features/core_logic.md](features/core_logic.md) → [data_structures.md](data_structures.md) → `compare/wire.py` |
| Колонки BOM mode 1/2, schema | [data_structures.md](data_structures.md) → `excel/schema.py` |
| Парсер TCL / deleted / адреса | [data_structures.md](data_structures.md) → `tcl/parser.py` |
| Формат отчётов | [data_structures.md](data_structures.md) → `report/formatters.py` + golden |
| GUI / pipeline / inbox | [features/core_logic.md](features/core_logic.md) → `app/gui.py`, `app/mail_inbox.py` |
| Новая фича | [Roadmap.md](Roadmap.md) → соответствующий docs |

---

## Стек (кратко)

- Python `>=3.10`, Windows (целевая ОС)
- Runtime: `pandas>=2.0`, `openpyxl>=3.1`, `python-dotenv>=1.0`, stdlib `tkinter`
- Сверка: без сети, Colab, Drive. Inbox (опционально): IMAP Mail.ru, только чтение
- Точка входа: `python -m app.main`
- Тесты: `python -m pytest tests -q` (нужен `pytest`)
