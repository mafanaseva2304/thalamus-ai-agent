from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List

class Embeddings(ABC):
    @abstractmethod
    def embed_documents(self, texts: List[str]) -> List[List[float]]: ...
    @abstractmethod
    def embed_query(self, text: str) -> List[float]: ...

class SentenceTransformerEmbeddings(Embeddings):
    def __init__(self, model: str):
        from sentence_transformers import SentenceTransformer
        self.model_name = model
        self.model = SentenceTransformer(model)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        to_embed = [("passage: " + t) for t in texts]
        embs = self.model.encode(to_embed, normalize_embeddings=True, show_progress_bar=False)
        return embs.tolist()

    def embed_query(self, text: str) -> List[float]:
        q = "query: " + text
        emb = self.model.encode([q], normalize_embeddings=True, show_progress_bar=False)[0]
        return emb.tolist()
