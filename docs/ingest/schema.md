# `thalamus.schemas.ingest` — `ChunkRecord`

Файл: `thalamus/schemas/ingest.py`

`ChunkRecord` — единый формат записи, которую ingest/pipelines передают в слой стора

---

## Структура

```python
from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass(slots=True)
class ChunkRecord:
    id: str
    text: str
    meta: Dict
    vector_kinds: Optional[List[str]] = None
```

---

## Поля

### `id: str`
Идентификатор чанка. Обычно детерминированный (например через `thalamus.ingest.id_canonical.chunk_id_from`)

### `text: str`
Текст чанка (основной payload для текстовых эмбеддингов)

### `meta: dict`
Метаданные чанка. минимум обычно содержит:
- `doc_id`, `doc_slug`, `source_path`
- `page_from`, `page_to`
- `section_path`
- `chunk_type`
- `modality`

Также могут содержать поля ассетов:
- `saved_uri` (для изображений/рендеров)

### `vector_kinds: list[str] | None`
Список видов представления, которые нужно посчитать и записать
Согласуется с embedder-ом и VectorStore

Примеры:
- `["text", "title_if_heading"]`
- `["caption", "image", "ocr_if_any"]`
