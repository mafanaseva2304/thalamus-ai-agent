from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import math

from .reranker import Reranker
from .embedder import Embeddings
from ..stores.vector_base import VectorStore
from ..schemas.retrieval import Hit

#TODO: добавить mmr

def _normalize_scores(scores: List[float], method: str = "minmax") -> List[float]:
    """нормализация скоров внутри одного канала"""
    if not scores:
        return []

    if method == "none":
        return list(scores)

    if method == "softmax":
        m = max(scores)
        exps = [math.exp(s - m) for s in scores]
        Z = sum(exps) or 1.0
        return [e / Z for e in exps]

    # default: minmax
    mn, mx = min(scores), max(scores)
    if mx - mn < 1e-9:
        # все одинаковые — считаем полезными, чтобы канал не обнулялся
        return [1.0 for _ in scores]
    return [(s - mn) / (mx - mn) for s in scores]

#TODO: уйти от ключа weaviate_uuid - один стор же
def _merge_and_rerank(
    hits_groups: List[List[Hit]],
    top_k: int,
    reranker: Optional[Reranker],
    query_text: Optional[str],
    rerank_max_candidates: Optional[int] = None,
    group_weights: Optional[List[float]] = None,
    enable_norm: bool = True,
    norm_method: str = "minmax",   # "minmax" | "softmax" | "none"
) -> List[Hit]:
    """объединяет несколько каналов
      - нормализует скоры внутри канала
      - умножает на вес канала
      - суммирует по одному id (thid/weaviate_uuid)
      - опционально прогоняет через reranker
    """
    if not hits_groups:
        return []
    
    # подогнать длину weights под количество групп
    n_groups = len(hits_groups)
    if not group_weights or len(group_weights) != n_groups:
        group_weights = [1.0] * n_groups

    combined: Dict[str, Hit] = {}
    fused_scores: Dict[str, float] = {}

    for gi, group in enumerate(hits_groups):
        if not group:
            continue

        raw_scores = [h.score for h in group]
        norm_scores = (
            _normalize_scores(raw_scores, method=norm_method if enable_norm else "none")
        )
        w = group_weights[gi]

        for h, n_s in zip(group, norm_scores):
            key = h.id or h.meta.get("thid") or h.meta.get("weaviate_uuid") or f"anon_{id(h)}"
            contrib = n_s * w

            if key not in combined:
                combined[key] = h
                fused_scores[key] = contrib
            else:
                # выбрать репрезентативный Hit (макс исх score)
                if h.score > combined[key].score:
                    combined[key] = h
                fused_scores[key] += contrib

    merged = list(combined.values())
    # прописываем финальный fused_score в Hit.score
    for h in merged:
        key = h.id or h.meta.get("thid") or h.meta.get("weaviate_uuid") or f"anon_{id(h)}"
        if key in fused_scores:
            h.score = fused_scores[key]

    # опциональный reranker
    if reranker and query_text and merged:
        base = merged
        if rerank_max_candidates is not None and rerank_max_candidates > 0:
            base = sorted(merged, key=lambda x: x.score, reverse=True)[
                : rerank_max_candidates
            ]
        order = reranker.rerank(query_text, [h.text for h in base], top_k=None)
        merged = [base[i] for i in order]

    merged_sorted = sorted(merged, key=lambda x: x.score, reverse=True)
    return merged_sorted[:top_k]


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
    retrieval_max_k: int = 100           # жесткий макс k при запросе к стору
    rerank_max_candidates: int = 50      # макс документов для кросс-энкодера

    # нормализаци и веса каналов
    enable_score_normalization: bool = True
    score_norm_method: str = "minmax"    # "minmax" | "softmax" | "none"

    # веса каналов внутри visual (image vs mm_text)
    weight_image: float = 0.7
    weight_mm_text: float = 1.0

    # веса каналов в мультимодальном search_mm (text vs visual)
    weight_text_channel: float = 1.0
    weight_visual_channel: float = 0.8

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
            m = h.meta or {}
            modality = str(m.get("modality", "text")).lower()

            # penalty только для основного текста, table/formula_context
            apply_len_penalty = modality in ("text", "table", "formula_context")

            if text and apply_len_penalty:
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
                chunk_type = str(m.get("chunk_type", "")).upper()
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
    
    def _search_mm_text_to_kind(
        self,
        query: str,
        vector_kind: str,
        top_k: int,
        where: Optional[Dict[str, Any]],
    ) -> List[Hit]:
        """текстовый запрос -> визуальное пространство (mm_text),
        поиск по указанному named-vector (image или mm_text)
        работает с любым VisualEmbeddings, который реализует embed_mm_text()
        """
        if not hasattr(self.embedder, "embed_mm_text"):
            return []

        vk = self._require_vector_kind(vector_kind)
        if vk is None:
            return []

        # текст -> визуальное пространство (SigLIP / CLIP)
        qv = self.embedder.embed_mm_text([query])[0]  # type: ignore[attr-defined]
        store_k = self._calc_store_k(top_k)
        hits = self.store.query(qv, k=store_k, where=where, vector_kind=vk)
        return self._apply_length_penalty(hits, top_k=top_k)

    def search_text_to_images(
        self,
        query: str,
        top_k: int = 8,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Hit]:
        """текст -> визуальное пространство -> поиск по image"""
        return self._search_mm_text_to_kind(
            query=query,
            vector_kind=self.image_vector_kind,
            top_k=top_k,
            where=where,
        )

    def search_text_to_mm_text(
        self,
        query: str,
        top_k: int = 8,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Hit]:
        """текст -> визуальное пространство -> поиск по mm_text"""
        return self._search_mm_text_to_kind(
            query=query,
            vector_kind=self.mm_text_vector_kind,
            top_k=top_k,
            where=where,
        )

    def search_visual(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        groups: List[List[Hit]] = []
        weights: List[float] = []

        if self.use_images:
            img_hits = self.search_text_to_images(query, top_k=top_k, where=where)
            if img_hits:
                groups.append(img_hits)
                weights.append(self.weight_image)

        if self.use_mm_text:
            mm_hits = self.search_text_to_mm_text(query, top_k=top_k, where=where)
            if mm_hits:
                groups.append(mm_hits)
                weights.append(self.weight_mm_text)

        if not groups:
            return []

        return _merge_and_rerank(
            groups,
            top_k=top_k,
            reranker=self.reranker,
            query_text=query,
            rerank_max_candidates=self.rerank_max_candidates,
            group_weights=weights,
            enable_norm=self.enable_score_normalization,
            norm_method=self.score_norm_method,
        )
    
    # комбинированный: сначала текст -> текст, параллельно текст -> изображения, объединить, опционально переранжировать
    def search_mm(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None, alpha: float = 0.5) -> List[Hit]:
        text_hits = self.search_text_hybrid(
            query, top_k=top_k, alpha=alpha, where=where, vector_kind=None
        )
        visual_hits = self.search_visual(query, top_k=top_k, where=where)

        groups: List[List[Hit]] = []
        weights: List[float] = []

        if text_hits:
            groups.append(text_hits)
            weights.append(self.weight_text_channel)

        if visual_hits:
            groups.append(visual_hits)
            weights.append(self.weight_visual_channel)

        if not groups:
            return []  

        return _merge_and_rerank(
            groups,
            top_k=top_k,
            reranker=self.reranker,
            query_text=query,
            rerank_max_candidates=self.rerank_max_candidates,
            group_weights=weights,
            enable_norm=self.enable_score_normalization,
            norm_method=self.score_norm_method,
        )
    
    def search(self, query: str, top_k: int = 8, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        # default: multimodal
        return self.search_mm(query, top_k=top_k, where=where, alpha=0.5)