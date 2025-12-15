# `vector_kinds`: какие векторы считать и как формируется payload

`ChunkRecord.vector_kinds` — список видов представления чанка, которые нужно проэмбеддить и записать

Примеры:
- `["text", "title_if_heading"]`
- `["caption", "image", "ocr_if_any"]`

`IngestPipeline` превращает логические виды в реальные (и выбирает payload)

---

## Нормализация видов (expand)

| Входной kind | Реальный kind | Payload |
|---|---|---|
| `text` | `text` | `ChunkRecord.text` |
| `title` | `title` | `ChunkRecord.text` |
| `title_if_heading` | `title` или пропуск | `ChunkRecord.text` только если `meta.heading_level` — int |
| `caption` | `caption` | `meta.caption` или fallback `ChunkRecord.text` |
| `mm_text` | `mm_text` | `meta.caption` или fallback `ChunkRecord.text` |
| `ocr` | `ocr` | `meta.ocr_text` (если есть) иначе `ChunkRecord.text` |
| `ocr_if_any` | `ocr` или пропуск | `meta.ocr_text`, только если не пустой |
| `image` | `image` | путь/URL из `meta.saved_uri` (нормализуется через `assets_root`) |

---

## Как считаются эмбеддинги

Пайплайн группирует payload-ы по реальным видам (kinds), затем считает эмбеддинги:

- `text/title/caption/ocr/mm_text` -> `embedder.embed_kind(kind, texts)`
- `image` -> `embedder.embed_image(paths)`

Для каждого kind пайплайн восстанавливает полный список векторов длины `batch_size`,
чтобы `VectorStore` мог записать мультивекторную запись по одному `id`.

---

## Передача в стор

В стор уходит:

```python
store.add_multivectors(ids, docs, metas, vectors_by_kind)
```

где `vectors_by_kind` — dict:

- ключ: `kind` (например `"text"`, `"title"`, `"image"`)
- значение: список векторов длины `len(ids)` (позиционно соответствует `ids`)
