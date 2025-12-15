from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional


ToolCallStatus = Literal["pending", "ok", "error"]


@dataclass
class ToolCall:
    """запрос на вызов инструмента от агента"""
    tool_name: str
    arguments: Dict[str, Any]


@dataclass
class ToolResult:
    """результат вызова инструмента"""
    tool_name: str
    status: ToolCallStatus
    output: Any
    error: Optional[str] = None


AgentEventType = Literal[
    "llm_step",     # очередной шаг рассуждения/сообщение LLM
    "tool_call",    # LLM запросил вызов инструмента
    "tool_result",  # мы вернули результат инструмента
    "final_answer", # конечный ответ агентa
]


@dataclass
class AgentEvent:
    """событие в ходе работы агента (для логов/стрима)"""
    type: AgentEventType
    data: Dict[str, Any]


@dataclass
class AgentResult:
    """финальный результат работы агента"""
    answer: str
    events: List[AgentEvent]
