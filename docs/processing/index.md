# `thalamus.processing` — обработка документа в артефакты для RAG

`thalamus.processing` — это слой, который **собирает вместе `thalamus.docio`** (ридеры, OCR, нормализация, чанкинг) и выдает **готовый набор артефактов** для дальнейшей индексации и RAG.

Ключевая точка входа в модуле: `process_document()`

---

## Что делает `process_document()`

На высоком уровне:

1. Выбирает reader (или использует переданный список reader-ов)
2. Парсит документ в блоки (`ParseResult`)
3. Присваивает `doc_id` и `block_id` (если ридер не назначил)
4. Нормализует текст и (опционально) удаляет колонтитулы
5. Формирует `section_path` по заголовкам (`sectionize`)
6. Строит текстовые чанки (`chunkize`)
7. Добавляет мультимодальные чанки для таблиц/изображений/формул
8. Пишет результаты в `out/<doc_slug>/…`
9. Возвращает путь `Path` на папку результата

---

## Быстрый старт

```python
from thalamus.processing.document import process_document

out_dir = process_document(
    "docs/sample.pdf",
    pre_ocr=True,  # для PDF
    base_meta={"lang": "ru", "vendor": "acme", "doc_type": "manual"},
)
print("Saved to:", out_dir)
```

---

## Выходные файлы

Структура папки результата (по умолчанию `settings.OUT_DIR`):

- `document.md` — текст документа (из структурированных блоков)
- `chunks.jsonl` — все чанки (текстовые + мультимодальные)
- `tables/…` — выгрузка таблиц
- `images/…` — локальные изображения (если удалось скопировать ассеты)
- `formulas/…` — локальные рендеры формул (если удалось скопировать ассеты)
- `config.json` — манифест обработки (параметры, счетчики, метаданные)

Подробно: см. `outputs.md`

---

## Кастомизация

- Передать **свои reader-ы**: `process_document(..., readers=[...])`
- Управлять порядком reader-ов: `reader_order=...` (через `get_readers(order=...)`)
- Управлять OCR: `pre_ocr=True/False`
- Управлять чанкингом: `chunk_strategy="fixed"|"recursive"|"semantic"`, `chunk_params={...}`
- Прокинуть доменные метаданные: `base_meta={...}`

См. `process_document.md` и `customization.md`

---

## Разделы документации

- [API: `process_document`](process_document.md)
- [Пайплайн обработки (шаги)](pipeline.md)
- [Выходные артефакты и форматы](outputs.md)
- [Мультимодальные чанки: таблицы, изображения, формулы](multimodal.md)
- [Ассеты: копирование изображений/рендеров, `saved_uri`](assets.md)
- [Кастомизация: readers, метаданные, чанкинг](customization.md)
- [Настройки `THALAMUS_*`, влияющие на processing](settings.md)
