# Модуль чтения и первичной обработки (docio)

`thalamus.docio` закрывает этап «сырой документ -> нормализованный текст/таблицы -> чанки»
Состоит из:
- **readers/** — детект и парсинг источника (PDF/DOCX/TXT/MD (будет расширяться));
- **normalize/** — очистка: удаление колонтитулов, дефисных переносов, фиксы единиц;
- **chunk/** — секционирование и разбиение на чанки;
- **ocr/** — OCR-помощники (Tesseract, ocrmypdf);
- **writers/** — запись промежуточных результатов (markdown, JSONL, CSV)

высокоуровневая функция: `thalamus.processing.document.process_document(...)`

## Быстрый старт

```python
from thalamus.processing.document import process_document

out_dir = process_document(
    "/path/to/file.pdf",
    reader_order="docling_then_fitz",  # или "fitz_then_docling"
    pre_ocr=False,
    base_meta={"lang": "ru"},
)
print(out_dir)  # .../out/<slug>/
```

Что появится в out/<slug>/:
* document.md — собранный по абзацам markdown;
* chunks.jsonl — чанки с метаданными;
* tables/ — таблицы в CSV + предпросмотр в Markdown;
* config.json — минимальный манифест процесса
