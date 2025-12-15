# thalamus.orchestration

Модуль **`thalamus.orchestration`** задает единый каркас “оркестрации” запроса пользователя:  
как из текста вопроса получить *структурированный контекст*, как выбрать *план исполнения* и как *исполнить план* (синхронно или в стриме)

Ключевая идея: прикладной ассистент (SidPak, корпоративный бот и т.п.) реализует свой `BaseOrchestrator`, а библиотека фиксирует общие типы и протоколы

## Состав модуля

- `context.py` — базовый структурированный контекст запроса: `QueryContextBase`
- `plan.py` — перечисление режимов исполнения: `ExecutionKind`, контейнер плана: `ExecutionPlan`
- `result.py` — единый ответ оркестратора: `OrchestrationResult`
- `base.py` — базовый абстрактный оркестратор: `BaseOrchestrator`
- `__init__.py` — публичный API модуля (ре-экспорты)

## Базовый жизненный цикл

### Sync (`ask`)
1. `extract_context(question)`  
2. `plan_execution(ctx)`  
3. `execute_plan(plan, ...)` -> `OrchestrationResult`

### Stream (`ask_stream`)
1. `extract_context(question)`  
2. `plan_execution(ctx)`  
3. `execute_plan_stream(plan, ...)` -> поток событий

> Формат событий стрима **намеренно не фиксирован**, но ожидается минимум:
> `{"type": "...", "data": ...}`

## Минимальный пример интеграции

Ниже — скелет доменного оркестратора. В реальном проекте внутри `execute_plan(...)`
обычно вызывается `RAGPipeline`, графовый стор, агентный слой и т.д.

```python
from dataclasses import dataclass
from typing import Optional, AsyncGenerator, Dict, Any

from thalamus.orchestration import (
    BaseOrchestrator, QueryContextBase,
    ExecutionKind, ExecutionPlan, OrchestrationResult
)

@dataclass
class MyContext(QueryContextBase):
    # доменные поля — по необходимости
    asset_id: Optional[str] = None

class MyOrchestrator(BaseOrchestrator[MyContext]):
    def extract_context(self, question: str, *, retrieval_mode: Optional[str] = None) -> MyContext:
        return MyContext(raw_question=question, preferred_mode=retrieval_mode)

    def plan_execution(self, ctx: MyContext) -> ExecutionPlan[MyContext]:
        return ExecutionPlan(kind=ExecutionKind.RAG, ctx=ctx)

    def execute_plan(self, plan: ExecutionPlan[MyContext], *, top_k: int,
                     dialog_context: Optional[str], max_tokens: int) -> OrchestrationResult[MyContext]:
        # здесь — вызовы ретривера/LLM/графа
        return OrchestrationResult(answer="...", sources=[], plan=plan)

    async def execute_plan_stream(self, plan: ExecutionPlan[MyContext], *, top_k: int,
                                  dialog_context: Optional[str], max_tokens: int,
                                  session_id: Optional[str] = None
                                  ) -> AsyncGenerator[Dict[str, Any], None]:
        yield {"type": "chunk", "data": "..." }
        yield {"type": "end", "data": None}
```

