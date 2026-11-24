from typing import Any, Dict, List, Optional

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


# Used by: `ToolScopes`; the tests also use it.
# Path: session_runtime/application/selector/tool_scopes.py
# Used for: The tools port a step sees: only the tools its scope allows.
class ScopedTools(McpToolsPort):
    """The tools port a step sees: only the tools its scope allows. A call goes through the scope of the step, so a tool it does not allow is refused by the
    adapter and no server is called; the `scope` a caller passes is ignored on purpose (the step's own scope always applies)."""

    _inner: McpToolsPort
    _scope: ToolScope

    def __init__(self, inner: McpToolsPort, scope: ToolScope) -> None:
        self._inner = inner
        self._scope = scope

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        if not self._scope.may_use(server_name):
            return []
        return [tool for tool in self._inner.list_tools(server_name) if self._scope.allows(
            server_name,
            tool.name.value,
        )]

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        return self._inner.call_tool(tool_name, arguments, scope=self._scope)
