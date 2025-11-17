# Высокоуровневый пайплайн (`thalamus.processing.document`)

Главная функция: `process_document(...)`  
Она оркестрирует: чтение -> нормализацию -> маркировку заголовков -> `sectionize()` -> `chunkize()` -> запись артефактов -> манифест

## Сигнатура

```python
from pathlib import Path
from thalamus.processing.document import process_document
from thalamus.docio.readers import Reader

def process_document(
    path: str,
    *,
    readers: list[Reader] | None = None,   # если передано — используется ТОЛЬКО этот список
    reader_order: str = "docling_then_fitz",
    pre_ocr: bool = False,
    out_folder: str | None = None,
    base_meta: dict | None = None,
    chunk_strategy: str | None = None,     # "fixed" | "recursive" | "semantic"
    chunk_params: dict | None = None,
) -> Path: ...
```

**Этапы**
1. **I/O и OCR (опционально)**
    Если `pre_ocr=True` и вход — PDF, вызывается `ocrmypdf` (lang из `settings.OCR_LANG`) для получения searchable-PDF
2. **Чтение**
    * Если `readers` передан — используем его (без дефолтной цепочки)
    * Иначе: `get_readers(order=...)` возвращает цепочку встроенных ридеров + зарегистрированные кастомные (`register_reader_factory`)
    Первый `Reader`, для которого `can_handle(path)` -> `True` и `parse()` вернул `ParseResult` - побеждает
3. **Сбор страниц и нормализация**
    * Группируем `TextBlock` по страницам, склеиваем абзацы в исходном порядке
    * Если `CLEAN_HEADERS_FOOTERS=True` и `HEADER_FOOTER_HINTS` непустой -> применяем `remove_headers_footers`
    * На каждый абзац — `dehyphenate` -> `normalize_spaces` -> `normalize_text`
4. **Маркировка заголовков**
    Если `USE_HEADINGS=True`, строки сравниваются с динамически компилируемыми regex из `settings.HEADING_PATTERNS`
5. **Секционирование**
    `sectionize()` строит `section_path` для каждого блока на основе помеченных заголовков (числовых и/или обычных)
6. **Чанкинг**
    `chunkize()` вызывает выбранную стратегию (по `chunk_strategy` или `settings.CHUNK_STRATEGY`), пробегает блоки, создае т чанки
    Заголовки — **всегда** отдельные чанки с `chunk_type="HEADING"`
7. **Запись**
    * `document.md` — текст: заголовки форматируются как `# ...`, абзацы — обычным текстом
    * `chunks.jsonl` — по одному JSON-объекту на чанк (`id`, `text`, `meta`)
    * `tables/` — CSV + Markdown предпросмотр для извлеченных таблиц
    * `config.json` — манифест параметров запуска: источник, стратегия/параметры чанкинга, читатели, базовая мета и пр.

### Пример: только свой ридер + фиксированный чанкер
```python
from thalamus.processing.document import process_document
from my_project.readers import JsonReader

out = process_document(
  "/data/spec.json",
  readers=[JsonReader(schema=...)],        # только он
  base_meta={"project": "X"},
  chunk_strategy="fixed",
  chunk_params={"chunk_size_chars": 1500, "overlap_chars": 150},
)
```

### Пример: дефолтные ридеры + рекурсивный чанкер
```python
out = process_document(
  "/docs/manual.pdf",
  reader_order="fitz_then_docling",
  base_meta={"lang": "ru", "doc_type": "manual"},
  chunk_strategy="recursive",
  chunk_params={"limit_chars": 1200, "overlap_chars": 120, "splits": ["\n\n","\n"," "]},
)
```

### Отладка определения заголовков
```python
import re
from thalamus.config import settings

# во время запуска (или через ENV) укажем паттерны
settings.HEADING_PATTERNS = [r"^\s*\d+(?:\.\d+)*\s", r"^#\s", r"^Глава\b"]
settings.USE_HEADINGS = True
```


