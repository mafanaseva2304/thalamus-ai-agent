from __future__ import annotations
from abc import ABC, abstractmethod
from typing import (
    Any,
    AsyncGenerator,
    Dict,
    Generic,
    Optional,
    TypeVar,
)

from .context import QueryContextBase
from .plan import ExecutionPlan, TContext
from .result import OrchestrationResult


T = TypeVar("T", bound=QueryContextBase)


class BaseOrchestrator(ABC, Generic[T]):
    """базовый оркестратор.
    общий протокол:
      - ask(...)        -> OrchestrationResult
      - ask_stream(...) -> поток событий (формат определяется реализацией)
      - extract_context -> парсинг запроса
      - plan_execution  -> выбор ExecutionPlan
      - execute_plan    -> исполнение плана (sync)
      - execute_plan_stream -> исполнение плана (stream)
    """

    def ask(
        self,
        question: str,
        *,
        top_k: int = 6,
        dialog_context: Optional[str] = None,
        max_tokens: int = 512,
        retrieval_mode: Optional[str] = None,
    ) -> OrchestrationResult[T]:
        """вход для sync-режима:
          1 extract_context
          2 plan_execution
          3 execute_plan
        """
        ctx = self.extract_context(question, retrieval_mode=retrieval_mode)
        plan = self.plan_execution(ctx)
        return self.execute_plan(
            plan,
            top_k=top_k,
            dialog_context=dialog_context,
            max_tokens=max_tokens,
        )

    async def ask_stream(
        self,
        question: str,
        *,
        top_k: int = 6,
        dialog_context: Optional[str] = None,
        max_tokens: int = 512,
        retrieval_mode: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """вход для stream-режима
          1 extract_context
          2 plan_execution
          3 execute_plan_stream

        формат событий определяется конкретной реализацией
        (минимум - {"type": "...", "data": ...})
        """
        ctx = self.extract_context(question, retrieval_mode=retrieval_mode)
        plan = self.plan_execution(ctx)
        async for event in self.execute_plan_stream(
            plan,
            top_k=top_k,
            dialog_context=dialog_context,
            max_tokens=max_tokens,
            session_id=session_id,
        ):
            yield event

    @abstractmethod
    def extract_context(
        self,
        question: str,
        *,
        retrieval_mode: Optional[str] = None,
    ) -> T:
        """парсинг запроса -> доменно-специфичный контекст (QueryContextBase)"""
        raise NotImplementedError

    @abstractmethod
    def plan_execution(self, ctx: T) -> ExecutionPlan[T]:
        """rule-based планировщик:
          - выбирает ExecutionKind
          - прикладывает текущий контекст
        """
        raise NotImplementedError

    @abstractmethod
    def execute_plan(
        self,
        plan: ExecutionPlan[T],
        *,
        top_k: int,
        dialog_context: Optional[str],
        max_tokens: int,
    ) -> OrchestrationResult[T]:
        """исполнение плана в sync-режиме"""
        raise NotImplementedError

    @abstractmethod
    async def execute_plan_stream(
        self,
        plan: ExecutionPlan[T],
        *,
        top_k: int,
        dialog_context: Optional[str],
        max_tokens: int,
        session_id: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """исполнение плана в stream-режим"""
        raise NotImplementedError
