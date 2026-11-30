from typing import Any, Dict, List, Optional, Sequence

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.application.ports.outbound.tools_port import ToolsPort


# Used by: `ActionExecutor`, `CodeStepContext`, `McpAction`, `ToolCaller`, `exchange_text()`, `message_with_history()`, `operator_extra()`, `planner_input()`,
# `safety_input()`, `selector_input()` and 4 more; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/code_step_context.py,
# session_runtime/application/runtime/steps/code/mcp_action.py, session_runtime/application/runtime/steps/code/tool_caller.py,
# session_runtime/application/runtime/steps/helpers/named_functions.py, session_runtime/application/runtime/tools/direct_tool_call.py,
# session_runtime/application/selector/flow_builder.py, session_runtime/application/selector/step_builder.py
# Used for: The MCP servers a step may use and how they are shown to the model (it was `mcp_servers.py`).
class ToolServers:
    """The MCP servers a step may use and how they are shown to the model (it was `mcp_servers.py`). `server_names` are the servers the step's scope allows;
    `tools` is the port the step sees (already scoped). Without a port every server is named and shown with no tools; with one, a server that offers no
    tools (it is down, or none of its tools is allowed) is left out for this message.

    `read_only_only` (the fast path has no safety gate, ADR-019): only the tools their server marks as read-only count, and a server with none is left out.
    """

    _names: List[str]
    _tools: Optional[ToolsPort]

    def __init__(self, server_names: Sequence[str], tools: Optional[ToolsPort] = None) -> None:
        self._names = list(server_names)
        self._tools = tools

    def _offered(self, server: str, read_only_only: bool) -> List[ToolDefinition]:
        offered: List[ToolDefinition] = []
        if self._tools is not None:
            offered = self._tools.list_tools(server)
        if not read_only_only:
            return offered
        read_only_tools = []
        for tool in offered:
            if tool.read_only.value:
                read_only_tools.append(tool)
        return read_only_tools

    def names(self, read_only_only: bool = False) -> List[str]:
        """The names of the servers the planner may choose."""
        return [name for name in self._names if self._tools is None or self._offered(
            name,
            read_only_only,
        )]

    def describe(self, read_only_only: bool = False) -> List[Dict[str, Any]]:
        """Each server as `{"name", "tools": [{"name", "description", "parameters"}]}`, plain data. The connection settings of a server are never shown."""
        servers: List[Dict[str, Any]] = []
        for name in self._names:
            tools = self._offered(name, read_only_only)
            if self._tools is not None and not tools:
                continue
            servers.append({
                "name": name,
                "tools": [
                    {
                        "name": tool.name.value,
                        "description": tool.description.value,
                        "parameters": dict(tool.parameters.value),
                    } for tool in tools],
            })
        return servers

    def offered_tool(self, tool_name: str) -> Optional[ToolDefinition]:
        """The tool as one of the servers lists it, or None when none does (the listing is the one the step sees: its scope applies)."""
        for name in self._names:
            for tool in self._offered(name, False):
                if tool.name.value == tool_name:
                    return tool
        return None

    def all_tools(self) -> List[ToolDefinition]:
        """Every tool of the servers the step may use, as the model is told about them (the operator is told these; the scope has already limited them)."""
        every_tool: List[ToolDefinition] = []
        for name in self._names:
            every_tool.extend(self._offered(name, False))
        return every_tool
