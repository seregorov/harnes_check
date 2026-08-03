# Проверка тест-программ — оффлайн GUI

Оффлайн-версия сверки BOM (Excel) и тест-программы (TCL/TSL).  
Логика соответствует пакету Colab `tcl_excel` **v5.2.2**.

## Требования

- Windows
- Python 3.10+
- Пакеты: `pandas`, `openpyxl`

## Установка

```bat
cd "%USERPROFILE%\Desktop\my py scripts\harness_check_offline"
python -m pip install -r requirements.txt
```

## Запуск

```bat
cd "%USERPROFILE%\Desktop\my py scripts\harness_check_offline"
python -m app.main
```

или:

```bat
python app\main.py
```

## Как пользоваться

1. Нажмите **Обзор…** и выберите Excel-файл BOM.
2. Выберите режим: **1 — цветной** или **2 — инженерский**.
3. Нажмите **Загрузить BOM** (если файл уже выбран через Обзор — загрузка идёт автоматически).
4. Выберите файл **TCL/TSL** и загрузите его.
5. В списке **Колонка CPN** выберите партномер (колонку с отметками X).
6. Нажмите **Сверить**.
7. Сводка появится в окне; полные отчёты сохраняются в папку `reports\<CPN>\`:
   - `report_<имя_tcl>.txt` — ошибки и отсутствующие провода
   - `success_<имя_tcl>.txt` — успешные совпадения

Кнопка **Открыть папку отчётов** открывает каталог `reports`.

## Тесты

```bat
python tests\build_fixtures.py
python -m pytest tests -q
```

(нужен `pytest`: `python -m pip install pytest`)

## Структура

```
harness_check_offline/
  harness_check/   — ядро сверки (парсер, BOM, compare, отчёты)
  app/             — GUI и pipeline
  reports/         — результаты проверок
  tests/           — unit- и golden-тесты
  AI Docs/         — документация для безопасной доработки (агент / человек)
```

Для агентов и доработок: см. [`AI Docs/README.md`](AI%20Docs/README.md).

## Соответствие Colab

| Colab | Offline |
|-------|---------|
| Setup + Drive | Локальные пути к файлам |
| `step_bom()` | Загрузка BOM в окне |
| `step_tcl()` | Загрузка TCL в окне |
| `step_compare()` | Кнопка «Сверить» |
| `ColabTools/reports/` | `./reports/` |
