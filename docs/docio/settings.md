# Настройки (`thalamus.config.settings`)

Все параметры задаются через `Settings(BaseSettings)` и могут переопределяться **ENV**-переменными
с префиксом `THALAMUS_`.

```python
from thalamus.config.settings import settings

# примеры чтения
print(settings.MIN_WORDS_PER_CHUNK)   # 120
print(settings.HEADING_PATTERNS)      # [...]
```

## Поля
* `OCR_LANG: str = "rus+eng"` — OCR (Tesseract/ocrmypdf)
* `OCR_DPI: int = 300` — DPI для растрирования PDF-страниц (при OCR в FitZ-ридере)
* `MIN_WORDS_PER_CHUNK: int = 120` / `MAX_WORDS_PER_CHUNK: int = 220` — границы окна чанка
* `CHUNK_OVERLAP_SENTENCES: int = 2` — оверлап в предложениях между соседними чанками
* `HEADING_PATTERNS: List[str]` — регэкспы для распознавания заголовков
* `HEADER_FOOTER_HINTS: List[str]` — хинты для удаления типовых колонтитулов
* `OUT_DIR: Path = Path("out")` — базовый выходной каталог

## Переопределение через ENV
```bash
export THALAMUS_MIN_WORDS_PER_CHUNK=80
export THALAMUS_MAX_WORDS_PER_CHUNK=180
export THALAMUS_CHUNK_OVERLAP_SENTENCES=1
export THALAMUS_OCR_LANG="rus+eng"
export THALAMUS_HEADING_PATTERNS='["^# ","^Глава\\b","^\\s*\\d+(?:\\.\\d+)*\\s"]'
```

