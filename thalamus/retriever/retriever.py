from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from .reranker import Reranker
from .embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..schemas.retrieval import Hit

def _merge_and_rerank(hits_groups: List[List[Hit]], top_k: int, reranker: Optional[Reranker], query_text: Optional[str]) -> List[Hit]:
    # слияние по max score на один id (thid)
    best: Dict[str, Hit] = {}
    for group in hits_groups:
        for h in group:
            key = h.id or h.meta.get("thid") or h.meta.get("weaviate_uuid") or ""
            if key not in best or h.score > best[key].score:
                best[key] = h
    merged = list(best.values())
    # опциональный перечет ранга кросс-энкодером
    if reranker and query_text and merged:
        order = reranker.rerank(query_text, [h.text for h in merged], top_k=None)
        merged = [merged[i] for i in order]
    return merged[:top_k]


@dataclass
class Retriever:
    store: VectorStore
    embedder: Embeddings
    reranker: Optional[Reranker] = None
    use_images: bool = True

    # текст -> текст (e5)
    def search_text(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, vector_kind: str = "text") -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        return self.store.query(qv, k=top_k, where=where, vector_kind=vector_kind)
    
    # гибрид BM25 + вектора по тексту
    def search_text_hybrid(self, query: str, top_k: int = 8, alpha: float = 0.5,
                           where: Optional[Dict[str, Any]] = None, vector_kind: str = "text") -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        return self.store.hybrid_query(query_text=query, query_embedding=qv, k=top_k, alpha=alpha, where=where, vector_kind=vector_kind)

    # текст -> изображения (через CLIP/SigLIP-текстовый энкодер) против image-векторов
    def search_text_to_images(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        # ожидается, что store поддерживает named vector "image"
        if not hasattr(self.embedder, "embed_query_text_for_images"):
            return []
        qv = self.embedder.embed_query_text_for_images([query])[0]
        return self.store.query(qv, k=top_k, where=where, vector_kind="image")
    
    # изображение -> изображения (near duplicate / визуально близкие контексты)
    def search_image(self, image_path: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        qv = self.embedder.embed_image([image_path])[0]
        return self.store.query(qv, k=top_k, where=where, vector_kind="image")

    # комбинированный: сначала текст -> текст, параллельно текст -> изображения, объединить, опционально переранжировать
    def search_mm(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, alpha: float = 0.5) -> List[Hit]:
        a = self.search_text_hybrid(query, top_k=top_k, alpha=alpha, where=where, vector_kind="text")
        b = self.search_text_to_images(query, top_k=top_k, where=where) if self.use_images else []
        return _merge_and_rerank([a, b], top_k=top_k, reranker=self.reranker, query_text=query)

    def search(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        # default: only text
        return self.search_mm(query, top_k=top_k, where=where, alpha=0.5)