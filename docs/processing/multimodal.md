# Мультимодальные чанки (таблицы, изображения, формулы)

Помимо обычных текстовых чанков processing добавляет чанки, которые представляют “не-текстовый” контент в текстовой форме

---

## Общий формат

Все мультимодальные чанки содержат в `meta`:
- `doc_id`
- `page_from = page_to = <page>`
- `section_path`
- `modality`
- `chunk_type`
- `source_block_ids = [<block_id>]`
- + общая мета документа и дополнительные поля (если доступны)

---

## Таблицы -> `ChunkType.TABLE`

Для каждой `TableBlock`:
- текст чанка строится как:
  - `caption` (если есть)
  - + несколько первых строк таблицы, сериализованных в таб-разделенный вид

`modality="table"`

---

## Изображения -> `ChunkType.FIGURE`

Для каждого `ImageBlock` создаются два типа чанков:

1) `modality="image_caption"` — caption / OCR-текст изображения  
2) `modality="image_context"` — ближайший текстовый контекст из документа

Контекст извлекается:
- по `meta.para_idx` (если доступно),
- иначе fallback по странице

---

## Формулы -> `ChunkType.FORMULA`

Для каждого `FormulaBlock` создаются два типа чанков:

1) `modality="formula"` — формула (`as_text` / `latex` / `mathml`)  
2) `modality="formula_context"` — ближайший текстовый контекст (по `para_idx` или fallback по странице)
