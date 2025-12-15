# thalamus.agent.mcp

Модуль `mcp.py` содержит адаптер `McpTool`, который позволяет подключать инструменты из внешнего MCP-сервера, приводя их к интерфейсу `thalamus.agent.Tool`

## McpClient (Protocol)

```python
class McpClient(Protocol):
    async def call_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> Any: ...
```

Это минимальный контракт клиента, который умеет вызывать MCP-инструменты
Реализация клиента находится **вне** этого модуля (в приложении/адаптере)

## McpTool

```python
@dataclass
class McpTool(Tool):
    client: McpClient
    server_name: str
    mcp_tool_name: str
    public_name: Optional[str] = None
    description: str = ""
    timeout_sec: Optional[float] = None
```

### spec

`McpTool.spec` возвращает `ToolSpec`:
- `name` = `public_name` (если задан) иначе `mcp_tool_name`
- `description` = `description` (если задан) иначе дефолтная строка вида:
  `MCP tool '<tool>' on server '<server>'`

### invoke()

`invoke(call)` вызывает:
```python
await client.call_tool(server_name, mcp_tool_name, call.arguments)
```

и возвращает:
- `ToolResult(status="ok", output=<result>)` при успехе
- `ToolResult(status="error", error=str(e))` при исключении

Важно:
- `timeout_sec` — только поле. Реальная логика таймаута должна быть реализована на стороне `McpClient` (или обертки вокруг него)

## Минимальный пример

```python
from thalamus.agent.mcp import McpTool

tool = McpTool(
    client=mcp_client,
    server_name="jira",
    mcp_tool_name="create_issue",
    public_name="jira_create_issue",
    description="Создать задачу в Jira",
)

# дальше tool можно передать в агента как обычный Tool
```

