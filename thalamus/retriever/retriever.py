from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from .reranker import Reranker
from .embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..schemas.retrieval import Hit

@dataclass
class Retriever:
    store: VectorStore
    embedder: Embeddings
    reranker: Optional[Reranker] = None

    def search(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        q_emb = self.embedder.embed_query(query)
        hits = self.store.query(q_emb, k=top_k, where=where)

        if self.reranker and hits:
            order = self.reranker.rerank(query, [h.text for h in hits], top_k=top_k)
            hits = [hits[i] for i in order]
        return hits
