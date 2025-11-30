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
    use_mm_text: bool = True

    text_vector_kind: str = "text"
    image_vector_kind: str = "image"
    mm_text_vector_kind: str = "mm_text"

    def _available_vector_kinds(self) -> List[str]:
        """получение доступных named-vectors из стора
        если стор не поддерживает named-vectors — return []
        """
        fn = getattr(self.store, "available_vector_kinds", None)
        if not callable(fn):
            return []
        try:
            kinds = fn()
        except Exception:
            return []
        return list(kinds or [])
    
    def _resolve_text_vector_kind(self, explicit: Optional[str]) -> Optional[str]:
        """
        Какой vector_kind использовать для обычного текстового поиска
        - если store single-vector -> None
        - если есть named-vectors:
            * explicit, если есть в списке
            * иначе self.text_vector_kind, если есть
            * иначе 'text', если есть
            * иначе первый из доступных
        """
        kinds = self._available_vector_kinds()
        if not kinds:
            return None

        if explicit and explicit in kinds:
            return explicit

        if self.text_vector_kind in kinds:
            return self.text_vector_kind

        if "text" in kinds:
            return "text"

        return kinds[0]
    
    def _require_vector_kind(self, kind: str) -> Optional[str]:
        kinds = self._available_vector_kinds()
        if not kinds:
            return None
        return kind if kind in kinds else None

    # текст -> текст (e5)
    def search_text(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, vector_kind: str = "text") -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        vk = self._resolve_text_vector_kind(vector_kind)
        return self.store.query(qv, k=top_k, where=where, vector_kind=vk)
    
    # гибрид BM25 + вектора по тексту
    def search_text_hybrid(self, query: str, top_k: int = 8, alpha: float = 0.5,
                           where: Optional[Dict[str, Any]] = None, vector_kind: Optional[str] = None) -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        vk = self._resolve_text_vector_kind(vector_kind)
        return self.store.hybrid_query(query_text=query, query_embedding=qv, k=top_k, alpha=alpha, where=where, vector_kind=vk)

    # изображение -> изображения (near duplicate / визуально близкие контексты)
    def search_image(self, image_path: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        if not hasattr(self.embedder, "embed_image"):
            return []
        vk = self._require_vector_kind(self.image_vector_kind)
        if vk is None:
            return []
        qv = self.embedder.embed_image([image_path])[0]  # type: ignore[attr-defined]
        return self.store.query(qv, k=top_k, where=where, vector_kind=vk)
    
    def _search_clip_text_to_kind(self, query: str, vector_kind: str,
        top_k: int, where: Optional[Dict[str, Any]]) -> List[Hit]:
        if not hasattr(self.embedder, "embed_query_text_for_images"):
            return []
        vk = self._require_vector_kind(vector_kind)
        if vk is None:
            return []
        qv = self.embedder.embed_query_text_for_images([query])[0]  # type: ignore[attr-defined]
        return self.store.query(qv, k=top_k, where=where, vector_kind=vk)

    def search_text_to_images(self, query: str,
        top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        return self._search_clip_text_to_kind(query=query, vector_kind=self.image_vector_kind, top_k=top_k, where=where)

    def search_text_to_mm_text(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        return self._search_clip_text_to_kind(query=query, vector_kind=self.mm_text_vector_kind, top_k=top_k, where=where)

    def search_visual(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        groups: List[List[Hit]] = []

        if self.use_images:
            img_hits = self.search_text_to_images(query, top_k=top_k, where=where)
            if img_hits:
                groups.append(img_hits)

        if self.use_mm_text:
            mm_hits = self.search_text_to_mm_text(query, top_k=top_k, where=where)
            if mm_hits:
                groups.append(mm_hits)

        if not groups:
            return []

        return _merge_and_rerank(groups, top_k=top_k, reranker=self.reranker, query_text=query)

    # комбинированный: сначала текст -> текст, параллельно текст -> изображения, объединить, опционально переранжировать
    def search_mm(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, alpha: float = 0.5) -> List[Hit]:
        text_hits = self.search_text_hybrid(query, top_k=top_k, alpha=alpha, where=where, vector_kind=None)
        visual_hits = self.search_visual(query, top_k=top_k, where=where)
        return _merge_and_rerank([text_hits, visual_hits], top_k=top_k, reranker=self.reranker, query_text=query)

    def search(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        # default: only text
        return self.search_mm(query, top_k=top_k, where=where, alpha=0.5)