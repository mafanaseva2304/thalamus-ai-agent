from __future__ import annotations
from typing import Iterable, List, Dict, Any, Optional
from .vector_base import VectorStore
from ..schemas.retrieval import Hit

class ChromaStore(VectorStore):
    def __init__(self, path: str, collection: str, space: str = "cosine"):
        import chromadb
        self.client = chromadb.PersistentClient(path=path)
        self.coll = self.client.get_or_create_collection(name=collection, metadata={"hnsw:space": space})
        self.space = space

    def add(self, ids, documents, metadatas, embeddings):
        self.coll.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def delete(self, ids: Iterable[str]) -> None:
        try:
            self.coll.delete(ids=list(ids))
        except Exception:
            pass

    def count(self) -> int:
        try:
            return self.coll.count()
        except Exception:
            return 0
        
    def query(self, query_embedding: List[float], k: int, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        res = self.coll.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        ids   = res.get("ids", [[]])[0]

        hits: List[Hit] = []
        for doc, meta, dist, _id in zip(docs, metas, dists, ids):
            sim = 1.0 - float(dist)
            if sim < 0: sim = 0.0
            if sim > 1: sim = 1.0
            hits.append(Hit(id=_id, text=doc, meta=meta or {}, score=sim))
        return hits