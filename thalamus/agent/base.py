from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict, List, Optional

from thalamus.orchestration import QueryContextBase
from .types import AgentEvent, AgentResult
from .tools import Tool


class BaseAgent(ABC):
    """базовый агент: многократные шаги LLM + инструменты"""

    def __init__(self, tools: Optional[List[Tool]] = None) -> None:
        self._tools = tools or []

    @property
    def tools(self) -> List[Tool]:
        return self._tools

    @abstractmethod
    async def run(
        self,
        question: str,
        *,
        ctx: Optional[QueryContextBase] = None,
        system_prompt: Optional[str] = None,
        dialog_context: Optional[str] = None,
        max_steps: int = 8,
    ) -> AgentResult:
        """запуск агента в 'one-shot' режиме (без стрима)"""
        raise NotImplementedError

    @abstractmethod
    async def run_stream(
        self,
        question: str,
        *,
        ctx: Optional[QueryContextBase] = None,
        system_prompt: Optional[str] = None,
        dialog_context: Optional[str] = None,
        max_steps: int = 8,
    ) -> AsyncGenerator[AgentEvent, None]:
        """пошаговый запуск агента с генерацией событий (для WebSocket/SSE)"""
        raise NotImplementedError
