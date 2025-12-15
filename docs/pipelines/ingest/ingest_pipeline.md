# API: `IngestPipeline`

Файл: `thalamus/pipelines/ingest.py`

```python
from thalamus.pipelines.ingest import IngestPipeline
```

---

## Схема

`IngestPipeline` принимает:

- `store: VectorStore` — запись документов и векторов
- `embedder: Embeddings` — расчет эмбеддингов по видам (kinds)
- `chunks: Iterable[ChunkRecord]` — поток чанков к индексации

---

## Параметры

```python
@dataclass
class IngestPipeline:
    store: VectorStore
    embedder: Embeddings
    batch_size: int = 64
    upsert: bool = False
    sanitize_meta: Callable[[Dict[str, Any]], Dict[str, Any]] = default_sanitize
    assets_root: str | None = None
```

### `batch_size`
Размер батча для эмбеддинга и записи в стор

### `upsert`
Если `True`, пайплайн перед записью пытается удалить записи по `id` в текущем батче,
после чего выполняет запись

### `sanitize_meta`
Функция нормализации метаданных. По умолчанию используется `thalamus.ingest.meta_sanitize.sanitize_meta`

### `assets_root`
Корень ассетов для случаев, когда `meta.saved_uri` хранит относительный путь
(например `images/foo.png`)
Используется только для `vector_kind="image"`

---

## Метод `run(chunks) -> int`

```python
total = pipeline.run(chunks_iter)
```

- батчит вход
- считает эмбеддинги по видам
- пишет в стор через `add_multivectors(...)`
- возвращает количество обработанных `ChunkRecord`

---

## Ожидаемые методы `VectorStore`

`IngestPipeline` использует:

- `store.add_multivectors(ids, docs, metas, vectors_by_kind)`
- `store.delete(ids)` (только при `upsert=True`)

---

## Ожидаемые методы `Embeddings`

`IngestPipeline` использует:

- `embedder.embed_kind(kind: str, texts: list[str]) -> list[list[float]]`
- `embedder.embed_image(paths: list[str]) -> list[list[float]]` (для kind `"image"`)
