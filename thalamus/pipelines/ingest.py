from __future__ import annotations
from typing import Iterable, List, Callable, Dict, Any
from dataclasses import dataclass

from ..schemas.ingest import ChunkRecord
from ..retriever.embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..ingest.meta_sanitize import sanitize_meta as _default_sanitize

def _to_batches(xs: List, n: int):
    for i in range(0, len(xs), n):
        yield xs[i:i+n]

@dataclass
class IngestPipeline:
    store: VectorStore
    embedder: Embeddings
    batch_size: int = 128
    upsert: bool = False
    sanitize_meta: Callable[[Dict[str, Any]], Dict[str, Any]] = _default_sanitize

    def run(self, chunks: Iterable[ChunkRecord]) -> int:
        buf: List[ChunkRecord] = list(chunks)
        if not buf:
            return 0

        ids = [c.id for c in buf]
        docs = [c.text for c in buf]
        metas = [self.sanitize_meta(c.meta) for c in buf]

        total = len(ids)
        for ids_b, docs_b, metas_b in zip(_to_batches(ids, self.batch_size),
                                          _to_batches(docs, self.batch_size),
                                          _to_batches(metas, self.batch_size)):
            embs = self.embedder.embed_documents(docs_b)
            if self.upsert:
                try:
                    self.store.delete(ids_b)
                except Exception:
                    pass
            self.store.add(ids_b, docs_b, metas_b, embs)
        return total
