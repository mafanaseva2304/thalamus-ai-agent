from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional

class Reranker(ABC):
    @abstractmethod
    def rerank(self, query: str, passages: List[str], top_k: Optional[int] = None, batch_size: int = 32) -> List[int]:
        """возвращает порядковые индексы passages в порядке убывания релевантности"""
        ...

class CrossEncoderReranker(Reranker):
    def __init__(self, model_name: str = "BAAI/bge-reranker-base"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, passages: List[str], top_k: Optional[int] = None, batch_size: int = 32) -> List[int]:
        pairs = [(query, p) for p in passages]
        scores = self.model.predict(pairs, batch_size=batch_size).tolist()
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return order if top_k is None else order[:top_k]
