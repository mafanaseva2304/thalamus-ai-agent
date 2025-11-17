# Модуль чтения и первичной обработки (`thalamus.docio`)

`thalamus.docio` закрывает этап **«сырой документ → нормализованный текст/таблицы/медиа → чанки»**

Состав:
- **readers/** — парсинг источников (PDF/DOCX/TXT/MD; расширяемо кастомными ридерами)
- **normalize/** — очистка: колонтитулы, дефисные переносы, нормализация единиц и символов
- **chunk/** — секционирование `sectionize()` и стратегии разбиения на чанки (`FixedSize/Recursive/Semantic (TODO)`)
- **ocr/** — вспомогательные обёртки для OCR (Tesseract, `ocrmypdf`)
- **writers/** — запись промежуточных артефактов (Markdown, JSONL, CSV)

Высокоуровневая функция: `thalamus.processing.document.process_document(...)`

## Быстрый старт

```python
from thalamus.processing.document import process_document

out_dir = process_document(
  path="/path/to/file.pdf",
  reader_order="docling_then_fitz",   # или "fitz_then_docling"
  pre_ocr=False,                      # при необходимости вызвать ocrmypdf
  base_meta={"lang": "ru"},           # добавится в meta каждого чанка
  # readers=[MyOnlyReader(...)]       # опционально: использовать только свой набор ридеров
  # chunk_strategy="fixed",           # "fixed" | "recursive" | "semantic"(TODO)
  # chunk_params={"chunk_size_chars": 1400, "overlap_chars": 140}
)
print(out_dir)  # => <settings.OUT_DIR>/<doc_slug>/
```

**Что появится в `out/<slug>/`**:
* `document.md` — восстановленный текст с заголовками (как # ...) и абзацами;
* `chunks.jsonl` — список чанков с метаданными;
* `tables/` — найденные таблицы в CSV + превью Markdown;
* `config.json` — манифест параметров запуска (читатели/стратегия/мета/и т.п.)

