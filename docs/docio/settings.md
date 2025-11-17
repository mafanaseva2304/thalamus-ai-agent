# Настройки (`thalamus.config.settings`)

Все поля читаются через `pydantic-settings` и могут быть переопределены **переменными окружения** с префиксом `THALAMUS_`.

```python
from thalamus.config.settings import settings

# примеры чтения
print(settings.MIN_WORDS_PER_CHUNK)   # 120
print(settings.HEADING_PATTERNS)      # [...]
print(settings.USE_HEADINGS)
print(settings.CHUNK_STRATEGY)
```

## Поля

### OCR
* `OCR_LANG: str = "rus+eng"` — OCR (Tesseract/ocrmypdf)
* `OCR_DPI: int = 300` — DPI для растрирования PDF-страниц (при OCR в `FitZReader`)

### Обнаружение заголовков и колонтитулы
* `USE_HEADINGS: bool = True` — включать маркировку заголовков
*  `HEADING_PATTERNS: List[str] = []` — список регэкспов для заголовков (компилируются динамически при обработке)
    Примеры: `^#\s`, `^\s*\d+(?:\.\d+)*\s`, `^Глава\b`, `^(Введение|Заключение)\b`
* `CLEAN_HEADERS_FOOTERS: bool = True` — включать эвристику удаления колонтитулов
* `HEADER_FOOTER_HINTS: List[str] = []` — подсказки для эвристики (строки, встречающиеся в колонтитулах)
Если оставить пустым — удаление колонтитулов отключено

### Стратегии чанкинга
* `CHUNK_STRATEGY: Literal["fixed","recursive","semantic"] = "recursive"`
* **Fixed**:
    * `FIXED_CHUNK_SIZE_CHARS: int = 1200`
    * `FIXED_CHUNK_OVERLAP_CHARS: int = 120`
* **Recursive**:
    * `RECURSIVE_LIMIT_CHARS: int = 1200`
    * `RECURSIVE_OVERLAP_CHARS: int = 120`
    * `RECURSIVE_SPLITS: List[str] = ["\n\n", "\n", " "]` — каскад    разделителей (параграф->строка->слово)
* **Semantic (TODO)**:
    * `SEM_SENT_EMB_MODEL: Optional[str] = None`
    * `SEM_SIM_THRESHOLD: Optional[float] = None`
    * `SEM_SIM_QUANTILE: Optional[float] = 0.85`
    * `SEM_MAX_CHARS: int = 1200`
    * `SEM_OVERLAP_SENTS: int = 1`

### Прочее
* `OUT_DIR: Path = Path("out")` — базовый выходной каталог

## Переопределение через ENV
```bash
export THALAMUS_USE_HEADINGS=true
export THALAMUS_HEADING_PATTERNS='["^#\\s","^\\\\s*\\\\d+(?:\\\\.\\\\d+)*\\\\s","^Глава\\\\b"]'
export THALAMUS_CLEAN_HEADERS_FOOTERS=true
export THALAMUS_HEADER_FOOTER_HINTS='["ВНИИМС","УТВЕРЖДЕНО","Лист №","Регистрационный №"]'

export THALAMUS_CHUNK_STRATEGY=recursive
export THALAMUS_RECURSIVE_LIMIT_CHARS=1400
export THALAMUS_RECURSIVE_OVERLAP_CHARS=140
export THALAMUS_RECURSIVE_SPLITS='["\\n\\n","\\n"," "]'
# или:
export THALAMUS_CHUNK_STRATEGY=fixed
export THALAMUS_FIXED_CHUNK_SIZE_CHARS=1500
export THALAMUS_FIXED_CHUNK_OVERLAP_CHARS=200
```

