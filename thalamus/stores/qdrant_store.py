from __future__ import annotations
from typing import Iterable, List, Dict, Any, Optional
from .vector_base import VectorStore
from ..schemas.retrieval import Hit

class QdrantStore(VectorStore):
    def __init__(self, host: str = "localhost", port: int = 6333, collection: str = "thalamus", distance: str = "Cosine"):
        from qdrant_client import QdrantClient
        from qdrant_client.http import models as qm
        self.client = QdrantClient(host=host, port=port)
        self.collection = collection
        self.distance = distance  # "Cosine", "Dot", "Euclid"

    def add(self, ids, documents, metadatas, embeddings):
        from qdrant_client.http import models as qm
        points = []
        for _id, doc, meta, emb in zip(ids, documents, metadatas, embeddings):
            payload = {"text": doc, **meta}
            points.append(qm.PointStruct(id=_id, vector=emb, payload=payload))
        self.client.upsert(collection_name=self.collection, points=points)

    def delete(self, ids: Iterable[str]) -> None:
        self.client.delete(collection_name=self.collection, points_selector=list(ids))

    def count(self) -> int:
        info = self.client.get_collection(self.collection)
        return int(getattr(info, "points_count", 0) or 0)
    
    def query(self, query_embedding: List[float], k: int, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        from qdrant_client.http import models as qm
        flt = None
        if where:
            must = [qm.FieldCondition(key=k, match=qm.MatchValue(value=v)) for k, v in where.items() if v is not None]
            if must:
                flt = qm.Filter(must=must)

        res = self.client.search(
            collection_name=self.collection,
            query_vector=query_embedding,
            query_filter=flt,
            limit=k,
            with_payload=True,
            with_vectors=False,
        )
        hits: List[Hit] = []
        for p in res:
            payload = p.payload or {}
            text = payload.pop("text", "")
            score = float(p.score or 0.0)
            if score < 0: score = 0.0
            hits.append(Hit(id=str(p.id), text=text, meta=payload, score=score))
        return hits
    

