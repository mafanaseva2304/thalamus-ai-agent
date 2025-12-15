# thalamus.agent.base

`BaseAgent` задает **единый интерфейс** для агентной логики: обычный запуск и стрим-события

```python
class BaseAgent(ABC):
    def __init__(self, tools: Optional[List[Tool]] = None) -> None: ...
    @property
    def tools(self) -> List[Tool]: ...

    async def run(...) -> AgentResult: ...
    async def run_stream(...) -> AsyncGenerator[AgentEvent, None]: ...
```

## tools

Агент хранит список инструментов, доступных во время выполнения:

- передайте список `Tool` в конструктор
- доступ к списку — через `agent.tools`

## run()

`run()` — режим *one-shot*:
- агент выполняет до `max_steps` шагов,
- накапливает события (внутренне),
- возвращает финальный `AgentResult(answer, events)`

Параметры:
- `question` — исходный запрос пользователя
- `ctx: QueryContextBase | None` — опциональный контекст из оркестратора (метаданные, preferred_mode, и т.д.)
- `system_prompt` — системная инструкция (если агент использует LLM)
- `dialog_context` — история диалога (строкой, например из `SessionManager`)
- `max_steps` — ограничение на число итераций (защита от зацикливания)

## run_stream()

`run_stream()` — режим с событиями:
- возвращает `AsyncGenerator[AgentEvent]`
- подходит для WebSocket/SSE, где UI хочет видеть:
  - промежуточные шаги,
  - вызовы инструментов,
  - результаты инструментов,
  - финальный ответ.

Семантика параметров аналогична `run()`

## Требования к реализациям

Любая конкретная реализация агента должна:
- уметь маппить LLM-вывод -> `ToolCall` (если используется LLM)
- вызывать нужный `Tool.invoke()`
- публиковать события (`AgentEvent`) в понятном порядке
- гарантировать завершение (через `max_steps` и/или собственные критерии остановки)

