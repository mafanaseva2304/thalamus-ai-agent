# thalamus.agent.types

`types.py` содержит **простые dataclass-типы**

## ToolCallStatus

```python
ToolCallStatus = Literal["pending", "ok", "error"]
```

Сейчас реально используется в `ToolResult.status`. Значение `"pending"` удобно для UI, когда вы хотите заранее показать, что инструмент «запрошен», но еще не завершен

## ToolCall

```python
@dataclass
class ToolCall:
    tool_name: str
    arguments: Dict[str, Any]
```

Описание:
- `tool_name` — имя инструмента **как его видит агент/LLM** (обычно совпадает с `ToolSpec.name`)
- `arguments` — аргументы вызова (уже распарсенный JSON/словарь)

## ToolResult

```python
@dataclass
class ToolResult:
    tool_name: str
    status: ToolCallStatus
    output: Any
    error: Optional[str] = None
```

Описание:
- `status="ok"` -> `output` содержит результат
- `status="error"` -> `error` содержит строку ошибки, `output` обычно `None`

## AgentEventType

```python
AgentEventType = Literal["llm_step", "tool_call", "tool_result", "final_answer"]
```

Семантика:
- `llm_step` — промежуточный шаг LLM (мысль/объяснение/подсказка/черновик)
- `tool_call` — LLM запросил инструмент
- `tool_result` — результат инструмента вернулся
- `final_answer` — конечный ответ агента

## AgentEvent

```python
@dataclass
class AgentEvent:
    type: AgentEventType
    data: Dict[str, Any]
```

`data` — гибкий словарь под нужды конкретной реализации агента
Типовые ключи:
- для `llm_step`: `{ "content": "..." }`
- для `tool_call`: `{ "call": ToolCall(...) }` или `{ "tool_name": ..., "arguments": ... }`
- для `tool_result`: `{ "result": ToolResult(...) }`
- для `final_answer`: `{ "answer": "..." }`

## AgentResult

```python
@dataclass
class AgentResult:
    answer: str
    events: List[AgentEvent]
```

`events` — полный трейс работы агента (удобно для логов/дебага/UI)

