# thalamus.agent.tools

`tools.py` описывает **унифицированную абстракцию инструмента** (tool), которую агент может вызывать по запросу LLM

## ToolSpec

```python
@dataclass
class ToolSpec:
    name: str
    description: str
```

Назначение:
- `name` — имя инструмента (будет фигурировать в `ToolCall.tool_name`)
- `description` — короткое человеческое описание для LLM

Примечание: сейчас `ToolSpec` минимален. В комментарии зафиксирован будущий план — добавить JSON Schema параметров.

## Tool

```python
class Tool(ABC):
    @property
    @abstractmethod
    def spec(self) -> ToolSpec: ...

    @abstractmethod
    async def invoke(self, call: ToolCall) -> ToolResult: ...
```

Контракт:
- `spec` должен быть стабилен (агент/LLM опирается на `spec.name`)
- `invoke()` обязан быть **асинхронным** и возвращать `ToolResult` в любом случае:
  - при успехе: `status="ok"`
  - при ошибке: `status="error"` + `error`

Рекомендация по реализации:
- валидировать входные `call.arguments`
- аккуратно сериализовать/ограничивать большие `output` для UI

