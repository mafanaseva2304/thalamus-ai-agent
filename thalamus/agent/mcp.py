from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Protocol

from .tools import Tool, ToolSpec
from .types import ToolCall, ToolResult


class McpClient(Protocol):
    """протокол клиента MCP, который нужен McpTool"""

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Any:
        """вызов MCP-инструмента:
          - server_name: идентификатор MCP-сервера (alias/имя подключения)
          - tool_name:   имя инструмента на этом сервере
          - arguments:   словарь аргументов (после парсинга JSON из LLM)
        """
        ...


@dataclass
class McpTool(Tool):
    """адаптер MCP-инструмента под протокол thalamus.agent.Tool"""

    client: McpClient
    server_name: str
    mcp_tool_name: str

    # имя, под которым инструмент будет виден LLM (если None, берет mcp_tool_name)
    public_name: Optional[str] = None

    # человеческое описание для LLM
    description: str = ""

    # опциональный timeout (только как поле, логика на стороне клиента)
    timeout_sec: Optional[float] = None

    @property
    def spec(self) -> ToolSpec:
        name = self.public_name or self.mcp_tool_name
        desc = (
            self.description
            or f"MCP tool '{self.mcp_tool_name}' on server '{self.server_name}'"
        )
        return ToolSpec(
            name=name,
            description=desc,
        )

    async def invoke(self, call: ToolCall) -> ToolResult:
        """вызов MCP-инструмент"""
        tool_name_for_llm = self.spec.name

        try:
            result = await self.client.call_tool(
                server_name=self.server_name,
                tool_name=self.mcp_tool_name,
                arguments=call.arguments or {},
            )
            return ToolResult(
                tool_name=tool_name_for_llm,
                status="ok",
                output=result,
                error=None,
            )
        except Exception as e:
            return ToolResult(
                tool_name=tool_name_for_llm,
                status="error",
                output=None,
                error=str(e),
            )
