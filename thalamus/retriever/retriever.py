from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from .reranker import Reranker
from .embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..schemas.retrieval import Hit

def _merge_and_rerank(
    hits_groups: List[List[Hit]],
    top_k: int,
    reranker: Optional[Reranker],
    query_text: Optional[str],
    rerank_max_candidates: Optional[int] = None,
) -> List[Hit]:
    # слияние по max score на один id (thid)
    best: Dict[str, Hit] = {}
    for group in hits_groups:
        for h in group:
            key = h.id or h.meta.get("thid") or h.meta.get("weaviate_uuid") or ""
            if key not in best or h.score > best[key].score:
                best[key] = h
    merged = list(best.values())
    # пересчет ранга кросс-энкодером
    if reranker and query_text and merged:
        # ограничиваем число кандидатов для reranker-а
        base = merged
        if rerank_max_candidates is not None and rerank_max_candidates > 0:
            # top по сырым score
            base = sorted(merged, key=lambda x: x.score, reverse=True)[
                : rerank_max_candidates
            ]
        order = reranker.rerank(query_text, [h.text for h in base], top_k=None)
        merged = [base[i] for i in order]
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

    #length-aware penalty настройки
    enable_length_penalty: bool = False
    min_chars: int = 0                  # мин длина текста; короче — выкинутся из выдачи
    length_ref_chars: int = 200         # len, когда текст "достаточно длинный"
    short_coeff: float = 0.3            # мин коэф для очень коротких текстов (0..1)
    heading_penalty: float = 0.5        # понижение для заголовков (chunk_type=HEADING)

    # oversampling / rerank
    retrieval_oversampling: float = 2.0  # во сколько раз больше, чем top_k, брать из стора
    retrieval_max_k: int = 128           # жесткий макс k при запросе к стору
    rerank_max_candidates: int = 50      # макс документов для кросс-энкодера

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
    
    def _calc_store_k(self, top_k: int) -> int:
        """считает сколько объектов запрашивать
        - умножить на oversampling
        - ограничить retrieval_max_k
        - не даст упасть ниже top_k и 1
        """
        if top_k <= 0:
            top_k = 1
        k = int(top_k * max(self.retrieval_oversampling, 1.0))
        if self.retrieval_max_k > 0:
            k = min(k, self.retrieval_max_k)
        if k < top_k:
            k = top_k
        return k

    ### length-aware rerank helpers
    def _apply_length_penalty(self, hits: List[Hit], top_k: int) -> List[Hit]:
        """применяет length-aware penalty к score и пересортировывает выдачу
        - если enable_length_penalty=False -> возвращаем как есть
        - если текст короче min_chars -> выкидываем hit
        - для остальных:
            score *= f(len(text)) * heading_factor
        """
        if not self.enable_length_penalty:
            return hits[:top_k]
        if not hits:
            return hits

        out: List[Hit] = []
        for h in hits:
            text = (h.text or "").strip()
            # если текста нет — оставляем как есть
            if text:
                if self.min_chars > 0 and len(text) < self.min_chars:
                    # слишком короткий текст
                    continue
                factor = 1.0
                # длиновой коэффициент от short_coeff до 1.0
                if self.length_ref_chars > 0:
                    L = len(text)
                    ratio = min(L / float(self.length_ref_chars), 1.0)
                    # линейная интерполяция между short_coeff и 1.0
                    factor *= self.short_coeff + (1.0 - self.short_coeff) * ratio
                # доп. penalty для заголовков
                chunk_type = str(h.meta.get("chunk_type", "")).upper()
                if "HEADING" in chunk_type:
                    factor *= self.heading_penalty

                h.score *= factor

            # если текста нет — не трогаем score
            out.append(h)

        # пересортировка по скору и обрезка
        out_sorted = sorted(out, key=lambda x: x.score, reverse=True)
        return out_sorted[:top_k]

    ### поиск

    # текст -> текст (e5)
    def search_text(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, vector_kind: str = "text") -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        vk = self._resolve_text_vector_kind(vector_kind)
        store_k = self._calc_store_k(top_k)
        hits = self.store.query(qv, k=store_k, where=where, vector_kind=vk)
        return self._apply_length_penalty(hits, top_k=top_k)
    
    # гибрид BM25 + вектора по тексту
    def search_text_hybrid(self, query: str, top_k: int = 8, alpha: float = 0.5,
                           where: Optional[Dict[str, Any]] = None, vector_kind: Optional[str] = None) -> List[Hit]:
        qv = self.embedder.embed_query_text([query])[0]
        vk = self._resolve_text_vector_kind(vector_kind)
        store_k = self._calc_store_k(top_k)
        hits = self.store.hybrid_query(
            query_text=query,
            query_embedding=qv,
            k=store_k,
            alpha=alpha,
            where=where,
            vector_kind=vk,
        )
        return self._apply_length_penalty(hits, top_k=top_k)

    # изображение -> изображения (near duplicate / визуально близкие контексты)
    def search_image(self, image_path: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        if not hasattr(self.embedder, "embed_image"):
            return []
        vk = self._require_vector_kind(self.image_vector_kind)
        if vk is None:
            return []
        qv = self.embedder.embed_image([image_path])[0]  # type: ignore[attr-defined]
        store_k = self._calc_store_k(top_k)
        return self.store.query(qv, k=store_k, where=where, vector_kind=vk)
    
    def _search_clip_text_to_kind(self, query: str, vector_kind: str,
        top_k: int, where: Optional[Dict[str, Any]]) -> List[Hit]:
        if not hasattr(self.embedder, "embed_query_text_for_images"):
            return []
        vk = self._require_vector_kind(vector_kind)
        if vk is None:
            return []
        qv = self.embedder.embed_query_text_for_images([query])[0]  # type: ignore[attr-defined]
        store_k = self._calc_store_k(top_k)
        hits = self.store.query(qv, k=store_k, where=where, vector_kind=vk)
        return self._apply_length_penalty(hits, top_k=top_k)

    def search_text_to_images(self, query: str,
        top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        return self._search_clip_text_to_kind(
            query=query,
            vector_kind=self.image_vector_kind,
            top_k=top_k,
            where=where,
        )

    def search_text_to_mm_text(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        return self._search_clip_text_to_kind(
            query=query,
            vector_kind=self.mm_text_vector_kind,
            top_k=top_k,
            where=where,
        )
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

        return _merge_and_rerank(
            groups,
            top_k=top_k,
            reranker=self.reranker,
            query_text=query,
            rerank_max_candidates=self.rerank_max_candidates,
        )
    # комбинированный: сначала текст -> текст, параллельно текст -> изображения, объединить, опционально переранжировать
    def search_mm(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, alpha: float = 0.5) -> List[Hit]:
        text_hits = self.search_text_hybrid(
            query, top_k=top_k, alpha=alpha, where=where, vector_kind=None
        )
        visual_hits = self.search_visual(query, top_k=top_k, where=where)
        return _merge_and_rerank(
            [text_hits, visual_hits],
            top_k=top_k,
            reranker=self.reranker,
            query_text=query,
            rerank_max_candidates=self.rerank_max_candidates,
        )
    
    def search(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        # default: multimodal
        return self.search_mm(query, top_k=top_k, where=where, alpha=0.5)