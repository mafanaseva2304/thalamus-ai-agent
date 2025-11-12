from __future__ import annotations
from typing import Iterable, List, Dict, Any, Optional
from .vector_base import VectorStore
from ..schemas.retrieval import Hit

class WeaviateStore(VectorStore):
    def __init__(self, url: str, class_name: str = "ThalamusChunk"):
        import weaviate
        self.client = weaviate.Client(url=url)
        self.class_name = class_name

    def add(self, ids, documents, metadatas, embeddings):
        with self.client.batch as batch:
            for _id, doc, meta, emb in zip(ids, documents, metadatas, embeddings):
                props = {"text": doc, **meta}
                batch.add_data_object(props, class_name=self.class_name, uuid=None, vector=emb)

    def delete(self, ids: Iterable[str]) -> None:
        pass

    def count(self) -> int:
        return -1

    def query(self, query_embedding: List[float], k: int, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        q = {
            "nearVector": {"vector": query_embedding},
            "limit": k,
        }
        res = self.client.query.get(self.class_name, ["text", "_additional { vector distance }"]).with_near_vector(q["nearVector"]).with_limit(k).do()
        hits: List[Hit] = []
        try:
            items = res["data"]["Get"][self.class_name]
            for it in items:
                text = it.get("text", "")
                add = it.get("_additional", {})
                dist = float(add.get("distance", 0.0))
                sim = 1.0 - dist
                if sim < 0: sim = 0.0
                hits.append(Hit(id="", text=text, meta={}, score=sim))
        except Exception:
            pass
        return hits
