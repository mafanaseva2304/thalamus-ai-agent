from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Protocol

from .types import ToolCall, ToolResult


@dataclass
class ToolSpec:
    """описание инструмента для LLM (name + schema)"""
    name: str
    description: str
    # сюда потом добавить JSON Schema параметров


class Tool(ABC):
    """абстракция инструмента для агента"""

    @property
    @abstractmethod
    def spec(self) -> ToolSpec:
        raise NotImplementedError

    @abstractmethod
    async def invoke(self, call: ToolCall) -> ToolResult:
        """вызов инструмента с параметрами из LLM"""
        raise NotImplementedError
