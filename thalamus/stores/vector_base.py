from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterable, List, Dict, Any, Optional
from ..schemas.retrieval import Hit


class VectorStore(ABC):
    """базовый интерфейс векторного стора
    - либо несколько коллекций по виду (text/title/caption/ocr/image),
    - либо одна коллекция с несколькими вектор-полями (если движок поддерживает)
    """

    @abstractmethod
    def add(self,
            ids: List[str],
            documents: List[str],
            metadatas: List[Dict[str, Any]],
            embeddings: List[List[float]]) -> None: ...

    @abstractmethod
    def add_multivectors(self,
                         ids: List[str],
                         documents: List[str],
                         metadatas: List[Dict[str, Any]],
                         vectors_by_kind: Dict[str, List[List[float]]]) -> None:
        """
        vectors_by_kind: { "text": [[...],[...],...], "title": [[...],...], ... }
        размерность каждого списка должна совпадать с len(ids)
        для пропусков допускается None/пустой список в конкретных позициях — реализация должна корректно игнорировать
        """
        ...

    @abstractmethod
    def delete(self, ids: Iterable[str]) -> None: ...

    @abstractmethod
    def count(self) -> int: ...

    @abstractmethod
    def query(self,
              query_embedding: List[float],
              k: int,
              where: Optional[Dict[str, Any]] = None,
              vector_kind: Optional[str] = None,
              return_vectors: bool = False) -> List[Hit]:
        """
        если return_vectors=True, реализация должна проставить Hit.vector
        эмбеддингом соответствующего vector_kind (или оставить None, если недоступно)
        """
        ...
    
    @abstractmethod
    def hybrid_query(self,
                     query_text: str,
                     query_embedding: Optional[List[float]],
                     k: int,
                     vector_kind: Optional[str] = None,
                     alpha: float = 0.5,
                     where: Optional[Dict[str, Any]] = None,
                     return_vectors: bool = False) -> List[Hit]:
        """
        если return_vectors=True, реализация должна проставить Hit.vector
        эмбеддингом векторного компонента (обычно text-эмбеддинг)
        """
        ...
