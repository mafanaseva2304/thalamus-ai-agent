# `thalamus.docio` — ввод документов, нормализация и чанкинг

`thalamus.docio` отвечает за первый этап пайплайна: взять «сырой» документ (PDF/DOCX/MD/TXT) и получить из него:
1) **структуру документа** (`ParseResult`: блоки текста/таблиц/изображений/формул),
2) опционально — **OCR** (для сканов),
3) **нормализацию текста** (колонтитулы, переносы, единицы),
4) **чанки** (`Chunk`) с метаданными, пригодными для индексации и фильтрации

> Важно: сам модуль `docio` дает строительные блоки. Оркестрация чтения/нормализации/чанкинга живет в `thalamus.processing` (см. docs/processing)

---

## Что на входе и что на выходе

**Вход:** путь к файлу (`path: str`)  
**Выход (reader):** `ParseResult` с блоками (`TextBlock/TableBlock/ImageBlock/FormulaBlock`)  
**Выход (chunking):** список `Chunk` с `chunk_id`, текстом и метаданными (страницы/секции/источники)

---

## Быстрый старт

### 1 Прочитать Markdown и сделать чанки

```python
from thalamus.docio.readers.text_md import MarkdownReader
from thalamus.docio.chunk.chunkers import sectionize, chunkize

reader = MarkdownReader()
res = reader.parse("doc.md")
if not res or res.empty():
    raise RuntimeError("empty parse result")

# на блоки текста — навесить section_path по заголовкам
blocks = sectionize(res.text_blocks)

# нарезать в чанки
chunks = chunkize(
    blocks,
    base_meta={"doc_id": res.doc_id or "doc_x"},
    strategy="recursive",
)

print(len(chunks), chunks[0].meta)
```

### 2 Сделать PDF «поисковым» перед разбором

```python
from thalamus.docio.ocr.ocrmypdf import make_searchable_pdf

searchable = make_searchable_pdf("scan.pdf", lang="rus+eng")
# дальше — searchable уже в PdfReader (в processing)
```

---

## Состав модуля

- `readers/` — ридеры исходников (`Reader` API + реализации)
- `ocr/` — OCR-обвязки (сейчас — `ocrmypdf`)
- `normalize/` — чистка/нормализация текстов
- `chunk/` — секционирование (`sectionize`) и стратегии чанкинга
- (связанные схемы) `thalamus.schemas.doc` — модели `ParseResult`, блоков и `Chunk`

---

## Расширяемость: пользовательские ридеры

Есть возможность использовать свой reader, реализовав интерфейс `Reader`, и дальше передать его в `thalamus.processing`

Скелет:

```python
from dataclasses import dataclass
from thalamus.docio.readers.base import Reader
from thalamus.schemas.doc import ParseResult, TextBlock

@dataclass
class MyReader(Reader):
    name: str = "my"

    def can_handle(self, path: str) -> bool:
        return path.lower().endswith(".myext")

    def parse(self, path: str) -> ParseResult | None:
        # собрать блоки
        return ParseResult(text_blocks=[TextBlock(page=1, text="...", is_heading=False)])
```

---

## Документация по подразделам

- [Схемы данных](schema.md)
- [Readers](readers.md)
- [OCR](ocr.md)
- [Нормализация](normalize.md)
- [Chunking](chunking.md)
- [Настройки `THALAMUS_*` для docio](settings.md)
