from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterable, List, Dict, Any, Optional
from ..schemas.retrieval import Hit

class VectorStore(ABC):
    @abstractmethod
    def add(self, ids: List[str], documents: List[str], metadatas: List[Dict[str, Any]], embeddings: List[List[float]]) -> None: ...
    @abstractmethod
    def delete(self, ids: Iterable[str]) -> None: ...
    @abstractmethod
    def count(self) -> int: ...
    @abstractmethod
    def query(self, query_embedding: List[float], k: int, where: Optional[Dict[str, Any]] = None) -> List[Hit]: ...