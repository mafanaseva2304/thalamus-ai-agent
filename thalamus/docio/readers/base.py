from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional
from ...schemas.doc import ParseResult

class Reader(ABC):
    name: str

    @abstractmethod
    def can_handle(self, path: str) -> bool: ...

    @abstractmethod
    def parse(self, path: str) -> Optional[ParseResult]: ...
