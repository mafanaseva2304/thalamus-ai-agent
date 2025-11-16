# Интеграция с векторными хранилищами

минимальные адаптеры для популярных стор. Все они следуют одному шаблону:

1. итерируем `ChunkRecord` из `iter_doc_chunks`/`iter_all_chunks`;
2. считаем эмбеддинги (`embed_text` — ваш код/модель);
3. санитизируем мету -> `sanitize_meta(meta)`;
4. делаем `upsert` (id, vector, payload/meta, текст).

## Общие заготовки

```python
from typing import Iterable, Dict, Any
from thalamus.ingest.corpus_loader import iter_all_chunks
from thalamus.ingest.meta_sanitize import sanitize_meta

def embed_text_batch(texts: list[str]) -> list[list[float]]:
    # подключите sentence-transformers / OpenVINO / onnxruntime — на ваш выбор
    raise NotImplementedError

def iter_records(out_root: str):
    from pathlib import Path
    for rec in iter_all_chunks(Path(out_root)):
        yield rec.id, rec.text, sanitize_meta(rec.meta)
```

## Chroma (chromadb)
```python
import chromadb
from chromadb.utils import embedding_functions

client = chromadb.PersistentClient(path=".chroma")
collection = client.get_or_create_collection(name="thalamus_chunks")

# пример с внешним эмбеддером
for batch in batched(iter_records("out"), 64):
    ids, texts, metas = zip(*batch)
    vecs = embed_text_batch(list(texts))
    collection.upsert(
        ids=list(ids),
        embeddings=vecs,
        documents=list(texts),
        metadatas=list(metas),
    )
```

## Qdrant
```python
from qdrant_client import QdrantClient
from qdrant_client.http.models import PointStruct

qdrant = QdrantClient(path=":memory:")  # или host/port
COLL = "thalamus_chunks"
DIM = 768

qdrant.recreate_collection(
    collection_name=COLL,
    vectors_config={"size": DIM, "distance": "Cosine"},
)

points = []
for i, (cid, text, meta) in enumerate(iter_records("out"), start=1):
    points.append(
        PointStruct(id=cid, vector=embed_text_batch([text])[0], payload={"text": text, **meta})
    )
    if i % 64 == 0:
        qdrant.upsert(collection_name=COLL, points=points)
        points.clear()
if points:
    qdrant.upsert(collection_name=COLL, points=points)
```

## Weaviate
```python
import weaviate
from weaviate.classes.config import Property, DataType, Configure
from weaviate.classes.init import AdditionalConfig, Timeout

client = weaviate.connect_to_local(
    additional_config=AdditionalConfig(timeout=Timeout(init=5, query=60)),
)

# схема (минимальная)
client.collections.delete("ThChunk", ignore_missing=True)
client.collections.create(
    name="ThChunk",
    vectorizer_config=Configure.Vectorizer.none(),  # внешние эмбеддинги
    properties=[
        Property(name="text", data_type=DataType.TEXT),
        Property(name="doc_title", data_type=DataType.TEXT),
        Property(name="lang", data_type=DataType.TEXT),
        Property(name="section_path_str", data_type=DataType.TEXT),
    ],
)

coll = client.collections.get("ThChunk")

# upsert
for cid, text, meta in iter_records("out"):
    vec = embed_text_batch([text])[0]
    coll.data.insert(
        properties={"text": text, **meta},
        vector=vec,
        uuid=cid,  # определяем собственный UUID (=s детермин. id)
    )

client.close()
```