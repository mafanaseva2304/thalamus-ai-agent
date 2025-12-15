# `thalamus.pipelines.ingest` — индексирование чанков в VectorStore

`thalamus.pipelines.ingest` — это прикладной слой, который берет `ChunkRecord` (получились на этапе `thalamus.ingest`)
и записывает их в `VectorStore` **в мультивекторном виде**

Ключевой объект: `IngestPipeline`

---

## Задача пайплайна

- батчировать входные `ChunkRecord`
- санитизировать `meta` (по умолчанию через `thalamus.ingest.sanitize_meta`)
- по `vector_kinds` решить, **какие представления** нужно эмбеддить (text/title/caption/ocr/image/…)
- посчитать эмбеддинги через `Embeddings`
- записать все в `VectorStore.add_multivectors(...)`

---

## Быстрый старт

```python
from pathlib import Path
from thalamus.ingest.corpus_loader import iter_all_chunks
from thalamus.pipelines.ingest import IngestPipeline

# store и embedder создаются фабриками/конфигом
pipeline = IngestPipeline(store=store, embedder=embedder, batch_size=64)

n = pipeline.run(iter_all_chunks(Path("out")))
print("Ingested:", n)
```

---

## Разделы документации

- [API: `IngestPipeline`](ingest_pipeline.md)
- [vector_kinds: расширение и правила payload](vector_kinds.md)
- [Работа с ассетами и `assets_root`](assets.md)
- [Примеры end-to-end](examples.md)
- [Схема данных `ChunkRecord`](../../ingest/schema.md)
