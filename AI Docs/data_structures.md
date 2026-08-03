# Data Structures

Связано: [README.md](README.md) · [features/core_logic.md](features/core_logic.md)

Источник: `harness_check/excel/schema.py`, `tcl/parser.py`, `utils.py`, `app/pipeline.py`, `report/save.py`.

---

## 1. Вход: Excel BOM

Лист по умолчанию: `sheet_name=0`. Все ячейки читаются как `str`. Пустые строки: `dropna(how="all")`. Имена колонок: `strip`, `\n` → пробел.

Строка заголовка ищется в первых 20 строках: нужно ≥2 keyword-совпадения в тексте строки; иначе `header_row_idx = 0`.

### Режим `1` — цветной

Keywords: `Wire Description`, `Colour`, `Drawing position`, `Cavity`.

| Ключ schema | Варианты имён колонок |
|-------------|----------------------|
| `wire` | Wire Description, Wire, Description |
| `color` | Colour / Description, Colour, Color, Wire Color |
| `from_item` | Drawing position 1, From Item, From Connector, From |
| `from_cavity` | Cavity 1, From Cavity, Pin |
| `to_item` | Drawing position 2, To Item, To Connector, To |
| `to_cavity` | Cavity 2, To Cavity |

CPN-колонки: столбцы **после** последней base-колонки, в которых есть хотя бы одна отметка X. Fallback — любой non-base столбец с X.

### Режим `2` — инженерский

Keywords: `Name`, `Color`, `From Item`, `To Item`, `Cavity`, `Status`.

| Ключ schema | Варианты |
|-------------|----------|
| `wire` | Name |
| `color` | Color |
| `from_item` | From Item |
| `from_cavity` | From Cavity |
| `to_item` | To Item |
| `to_cavity` | To Cavity |

CPN-колонки: все столбцы **справа от** `Status`/`STATUS`, фильтр по наличию X.

Пример фикстуры `tests/fixtures/sample_bom.xlsx`:

```
Name | Color | From Item | From Cavity | To Item | To Cavity | Status | CPN_A
W100 | WH    | CONN(10)  | 1           | CONN(20)| 2         | OK     | X
```

### Отметка X (`is_x_marked`)

После `strip().upper()` и удаления `|`/пробелов значение ∈ `{X, TRUE, 1}`. NaN → False.

### Объект `schema` (dict)

```python
{
  "wire": str,
  "color": str,
  "from_item": str,
  "from_cavity": str,
  "to_item": str,
  "to_cavity": str,
  "base_columns": list[str],
  "partnum_cols": list[str],   # CPN с хотя бы одним X
}
```

Любой из 6 обязательных ключей `None` → `RuntimeError("Не найдены обязательные колонки: ...")`.

`make_work_frame`: только `base_columns + partnum_cols` (без дублей).

### Строка после `collect_excel_rows`

Берутся только строки с X в выбранной CPN-колонке и непустым wire (`clean_wire_id`).

```python
{
  "wire": str,
  "color": str,          # upper
  "from_item": str,
  "from_cavity": str,    # clean_cavity: хвостовой .0 убран
  "to_item": str,
  "to_cavity": str,
}
```

Если X есть, а wire пуст — warning в stdout, строка пропускается.

---

## 2. Вход: TCL / TSL

Чтение: UTF-8, `errors="ignore"`.

### `tcl_data`

`dict[str, list[dict]]` — ключ = wire id, значение = список CONNECTION.

Элемент CONNECTION:

```python
{
  "type": "CONNECTION",
  "raw": str,
  "wire": str,
  "color": str | None,     # upper; "/" в цвете → "-"
  "addresses": [addr, ...],
  "line_num": int,
}
```

### Address (`classify_address`)

```python
{
  "raw": str,
  "clean": str,
  "type": "numeric" | "named",
  "is_technical": bool,   # хвост "+" / tech twin-DP; в match пропускаются
  "dp": str | None,
  "cav": str | None,
  "value": str | None,    # для named
}
```

Примеры:

- numeric: `10/1`, `65_2/22.35`, `3|203/15`
- named: `:SPL1`, `:E3FB1-12A`
- technical: `65_2+/22.36`, хвост `80/9+` (не трогать `D+/1` как tech-маркер разъёма)

### Синтаксисы строк (`universal_parser`)

1. `C (W100-WH; 10/1, 20/2);`
2. compact `wire-COLOR; addrs` внутри скобок
3. `TestConnection('3162/BJ',"46/D1", "32/C")` и аналоги Connection

Не-CONNECTION / COMMENT не попадают в `tcl_data` как соединения.

### `deleted: set[str]`

Wire id из DELETED-паттернов (комментарии / DELETE). Пример: `; W999-RD Deleted` → `"W999"`.

### `tcl_all: int`

Число распознанных CONNECTION (с дублями по wire).

---

## 3. Session / Result (`app/pipeline.py`)

### `BomSession`

`path`, `mode` (`"1"`|`"2"`), `df`, `schema`, `header_row_idx`, `file_name`

### `TclSession`

`path`, `file_name`, `tcl_data`, `tcl_all`, `deleted`

### `CompareResult`

`cpn`, `perfect`, `errors`, `missing`, `successes`, `excel_count`,  
`report_path`, `success_path`, `report_text`, `success_text`  
+ property `summary` для GUI.

`errors` / `missing` / `successes` — уже **отформатированные текстовые блоки**, не сырые dict.

---

## 4. Выход: TXT-отчёты

Корень: `reports/` рядом с корнем проекта (`default_reports_root`).

Путь: `reports/<sanitize_folder_name(CPN)>/`

| Файл | Содержимое |
|------|------------|
| `report_<tcl_stem>.txt` | сводка + ошибки + missing/deleted |
| `success_<tcl_stem>.txt` | только успешные блоки |

Sanitize CPN: символы `<>:"/\|?*` → `_`; пустое имя → `UNKNOWN_CPN`.

Повторная сверка с тем же CPN и stem TCL **перезаписывает** файлы (истории с timestamp нет).

Контракт текста: `tests/fixtures/golden/report_sample.txt`, `success_sample.txt` (mode 2, CPN_A).

---

## 5. Валидации (кратко)

| Условие | Поведение |
|---------|-----------|
| mode не `1`/`2` | `ValueError` |
| BOM/TCL не найден | `FileNotFoundError` |
| нет обязательных колонок | `RuntimeError` |
| нет `partnum_cols` при compare | `RuntimeError` |
| CPN не из списка | `ValueError` |
| пустой TCL | сверка возможна: все X → missing |
