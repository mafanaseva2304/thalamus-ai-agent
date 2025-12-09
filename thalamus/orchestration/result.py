from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Generic, List, TypeVar

from .context import QueryContextBase
from .plan import ExecutionPlan


T = TypeVar("T", bound=QueryContextBase)


@dataclass
class OrchestrationResult(Generic[T]):
    """ответ оркестратора:
      - answer  — текст ответа для пользователя
      - sources — источники / evidence (формат свободный, обычно как в RAG)
      - plan    — использованный ExecutionPlan
    """
    answer: str
    sources: List[Dict[str, Any]]
    plan: ExecutionPlan[T]
