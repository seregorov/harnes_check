# Лог изменений — harness_check_offline

**Назначение:** журнал того, что **уже сделано** (версии, даты, факты релиза).  
Планы и очередь доработок — только в [`AI Docs/Roadmap.md`](AI%20Docs/Roadmap.md). Сюда планы не писать.

Baseline логики: Colab `tcl_excel` **5.2.2** (2026-07-25).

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
