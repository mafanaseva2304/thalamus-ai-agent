# Выходные артефакты (out/*)

`process_document()` пишет результаты в `out_dir = settings.OUT_DIR / out_folder / doc_slug`

---

## `document.md`

Markdown-представление документа, построенное из `TextBlock` после нормализации и `sectionize()`

---

## `chunks.jsonl`

JSONL-файл со всеми чанками (по одной записи на строку)
Включает:
- текстовые чанки,
- мультимодальные чанки (таблицы/картинки/формулы)

Типичные поля в `meta`:
- `doc_id`, `doc_slug`, `doc_title`, `source_path`
- `page_from`, `page_to`
- `section_path`
- `chunk_type`
- `modality`
- `source_block_ids`
- доменные поля из `base_meta`

---

## `tables/…`

Экспорт таблиц из `ParseResult.tables`

---

## `images/…` и `formulas/…`

Локальные ассеты, если их удалось разрешить и скопировать
Также в чанках может появляться `meta.saved_uri` (относительный путь внутри `out_dir` или исходный URL)

---

## `config.json`

Манифест обработки. 
Содержит:
- параметры запуска (`reader_order`, `pre_ocr`, `chunking`)
- `base_meta`
- список использованных reader-ов
- счетчики блоков и чанков
- timestamp генерации
