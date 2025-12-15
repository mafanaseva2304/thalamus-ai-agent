# Настройки `docio` (`thalamus.config.settings`)

Файл: `thalamus/config/settings.py`  
Настройки читаются через `pydantic_settings.BaseSettings` с префиксом `THALAMUS_`.

---

## Как задавать значения

- простые типы: `THALAMUS_USE_HEADINGS=false`
- списки (`List[str]`) в окружении обычно задаются JSON-строкой:
  - `THALAMUS_RECURSIVE_SPLITS='["\\n\\n", "\\n", " "]'`

---

## OCR

- `OCR_LANG: str = "rus+eng"`
- `OCR_DPI: int = 300`

**Замечание:** текущая функция `make_searchable_pdf()` принимает `lang` параметром и **не использует `OCR_DPI`**. **Будет реализовано к следующей версии**

---

## Заголовки/колонтитулы

- `USE_HEADINGS: bool = True` — использовать ли заголовки при обработке (как правило, да)
- `CLEAN_HEADERS_FOOTERS: bool = False` — удалять ли колонтитулы (эвристически)

Подсказки:
- `HEADING_PATTERNS: List[str]` — дополнительная логика поиска заголовков
- `HEADER_FOOTER_HINTS: List[str]` — подсказки для `remove_headers_footers()`:
  строки считаются шумом, если они часто встречаются и содержат один из hints.

---

## Стратегия чанкинга

- `CHUNK_STRATEGY: Literal["fixed","recursive","semantic"] = "recursive"`

### Параметры `fixed`

- `FIXED_CHUNK_SIZE_CHARS: int = 1200`
- `FIXED_CHUNK_OVERLAP_CHARS: int = 120`

### Параметры `recursive`

- `RECURSIVE_LIMIT_CHARS: int = 1200`
- `RECURSIVE_OVERLAP_CHARS: int = 120`
- `RECURSIVE_SPLITS: List[str] = ["\n\n", "\n", " "]`

### Параметры `semantic` (пока TODO)

- `SEM_SENT_EMB_MODEL: str | None`
- `SEM_SIM_THRESHOLD: float | None`
- `SEM_SIM_QUANTILE: float = 0.85`
- `SEM_MAX_CHARS: int = 1200`
- `SEM_OVERLAP_SENTS: int = 1`

---

## Выходной каталог

- `OUT_DIR: Path = Path("out")`

---

## Примеры env

```bash
# включить очистку колонтитулов + задать подсказки
export THALAMUS_CLEAN_HEADERS_FOOTERS=true
export THALAMUS_HEADER_FOOTER_HINTS='["ООО", "Confidential", "Стр."]'

# fixed чанкинг
export THALAMUS_CHUNK_STRATEGY=fixed
export THALAMUS_FIXED_CHUNK_SIZE_CHARS=1400
export THALAMUS_FIXED_CHUNK_OVERLAP_CHARS=150

# recursive сплиты
export THALAMUS_RECURSIVE_SPLITS='["\\n\\n", "\\n", " "]'
```
