# schemas.retrieval

Файл: `thalamus/schemas/retrieval.py`

## Hit

`Hit` — элемент выдачи retrieval слоя

```python
@dataclass(slots=True)
class Hit:
    id: str
    text: str
    meta: Dict[str, Any]
    score: float
    vector: Optional[List[float]] = None
```

Поля:
- `id` — идентификатор объекта в сторе (обычно детерминированный `ChunkRecord.id`, например `thid:...`)
- `text` — текст чанка (или подпись/контекст для мультимодальных чанков)
- `meta` — метаданные (должны быть сериализуемыми; обычно результат `sanitize_meta`)
- `score` — similarity score, используемый для сортировки (после fusion/rerank может быть заменен на fused score)
- `vector` — вектор, по которому считался `score` (опционально)  
  Нужен для MMR (`return_vectors=True` в запросе к стору)

Рекомендация: в `meta` хранить как минимум:

- `doc_id`, `doc_slug`, `doc_title`
- `page_from`, `page_to`
- `section_path` или `section_path_str`
- `chunk_type`, `modality`

