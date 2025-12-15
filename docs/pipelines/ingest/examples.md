# Примеры end-to-end

## 1 Индексация всех документов из `out/`

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_all_chunks
from thalamus.pipelines.ingest import IngestPipeline

pipeline = IngestPipeline(store=store, embedder=embedder, batch_size=64)
n = pipeline.run(iter_all_chunks(Path("out")))
print("Ingested:", n)
```

---

## 2 Индексация одного документа с корректным `assets_root`

Если индексируется конкретная папка документа, удобно явно задать `assets_root`
(чтобы `saved_uri="images/..."` превращался в корректный путь):

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_doc_chunks
from thalamus.pipelines.ingest import IngestPipeline

doc_dir = Path("out/manual_1")
pipeline = IngestPipeline(store=store, embedder=embedder, assets_root=str(doc_dir))

n = pipeline.run(iter_doc_chunks(doc_dir))
print("Ingested:", n)
```

---

## 3 Upsert-режим

```python
pipeline = IngestPipeline(store=store, embedder=embedder, upsert=True)
pipeline.run(iter_all_chunks(Path("out")))
```

---

## 4 Свой sanitize_meta

```python
from thalamus.pipelines.ingest import IngestPipeline

def my_sanitize(meta: dict) -> dict:
    meta = dict(meta)
    meta["tenant"] = "sidpak"
    return meta

pipeline = IngestPipeline(store=store, embedder=embedder, sanitize_meta=my_sanitize)
```
