# thalamus.agent

Модуль `thalamus.agent` задает **минимальное ядро агентного цикла**: типы событий, абстракции инструментов (tools) и базовый интерфейс агента для режима *one-shot* и *stream*

Агент в Thalamus — это компонент, который делает несколько шагов, на каждом шаге может:
- сгенерировать промежуточное сообщение LLM,
- запросить вызов инструмента,
- получить результат инструмента,
- сформировать финальный ответ

## Что входит в модуль

- `types.py` — типы: `ToolCall`, `ToolResult`, `AgentEvent`, `AgentResult`
- `tools.py` — абстракция инструмента: `Tool` и описание `ToolSpec`
- `base.py` — базовый интерфейс агента `BaseAgent`
- `mcp.py` — адаптер MCP-инструмента `McpTool` + протокол клиента `McpClient`
- `__init__.py` — публичный API модуля

## Быстрый пример интеграции

Ниже — типовой паттерн: агент получает список `Tool`, запускается в обычном режиме и возвращает `AgentResult`

```python
from thalamus.agent import BaseAgent, Tool

agent: BaseAgent = ...
result = await agent.run(
    "Создай задачу: исправить баг в ретривере",
    max_steps=8,
)
print(result.answer)
```

Для UI/WebSocket/SSE обычно используется `run_stream()`:

```python
async for ev in agent.run_stream("Собери сводку по документам", max_steps=8):
    if ev.type == "tool_call":
        ...
    if ev.type == "final_answer":
        ...
```

## Контракты

### Инструменты (tools)
- Каждый инструмент обязан иметь:
  - `spec: ToolSpec` (как инструмент будет виден LLM)
  - `invoke(call: ToolCall) -> ToolResult` (фактический вызов)

### События (events)
- Поток событий `run_stream()` возвращает `AgentEvent`
- Минимально полезная схема: шаг LLM -> tool_call -> tool_result -> ... -> final_answer

