# thalamus.agent.__init__

Файл агрегирует публичные сущности пакета и формирует стабильный импортный API

```python
from thalamus.agent import (
    AgentEvent, AgentResult, ToolCall, ToolResult,
    Tool, ToolSpec,
    BaseAgent,
)
```

Экспортируемые имена:
- `AgentEvent`, `AgentResult` — события и итог агентного запуска
- `ToolCall`, `ToolResult` — запрос/результат инструмента
- `Tool`, `ToolSpec` — абстракции инструмента
- `BaseAgent` — базовый интерфейс агента

