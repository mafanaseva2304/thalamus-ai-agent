from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, auto
from typing import Generic, TypeVar

from .context import QueryContextBase


TContext = TypeVar("TContext", bound=QueryContextBase)


class ExecutionKind(Enum):
    """базовые режимы исполнения
    - RAG:              обычный путь через retriever + LLM
    - GRAPH_ONLY:       только граф (без ретривера/LLM или с минимальным LLM поверх графа)
    - GRAPH_PLUS_RAG:   граф сужает область, потом RAG (с filters)
    - LLM_ONLY:         LLM без внешних знаний
    - AGENT:            делегирование в агентный пайплайн (tool-calls, mcp...)
    """
    RAG = auto()
    GRAPH_ONLY = auto()
    GRAPH_PLUS_RAG = auto()
    LLM_ONLY = auto()
    AGENT = auto()


@dataclass
class ExecutionPlan(Generic[TContext]):
    """решение планировщика:
      - какой режим использовать
      - с каким контекстом
    """
    kind: ExecutionKind
    ctx: TContext
