from typing import Any, Dict, List, Optional, Tuple

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


class FakeMcpTools(McpToolsPort):
    """MCP servers in memory: the tools each one offers and the answer of each tool. A tool with no answer raises NotImplementedError, as a port that
    cannot call a tool does. Every call is remembered (the name and the scope, and the arguments for the test to read; they never reach a log)."""

    tools: Dict[str, List[ToolDefinition]]
    answers: Dict[str, ToolAnswer]
    calls: List[Tuple[str, Dict[str, Any], Optional[ToolScope]]]

    def __init__(self, tools: Optional[Dict[str, List[ToolDefinition]]] = None, answers: Optional[Dict[str, ToolAnswer]] = None) -> None:
        self.tools = dict(tools or {})
        self.answers = dict(answers or {})
        self.calls = []

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        return list(self.tools.get(server_name, []))

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        self.calls.append((tool_name, dict(arguments), scope))
        if tool_name not in self.answers:
            raise NotImplementedError(tool_name)
        return self.answers[tool_name]
