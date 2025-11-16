# Схемы данных ingest

```python
@dataclass(slots=True)
class ChunkRecord:
    id: str   # детерминированный ID, см. id_canonical.chunk_id_from_text
    text: str
    meta: Dict
```

* `id` генерируется детерминированно из канонизированного текста — это удобно для идемпотентных upsert-операций (повторная загрузка не создаст дубликаты)
* `meta` — исходная мета из пайплайна обработки (включая `section_path`, `doc_title`, `lang`, ...)
* Перед записью в хранилище рекомендуется прогонять через `sanitize_meta(...)`