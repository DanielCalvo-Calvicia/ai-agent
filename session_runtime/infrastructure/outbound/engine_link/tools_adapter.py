from typing import Any, Dict, List, Optional

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from engine.infrastructure.inbound.session_runtime_link.routes.tools_adapter import ToolsAdapter
from session_runtime.application.mappers.outbound.tools.tool_link_mappers import engine_tool_call_of, tool_answer_of_dto, tool_definition_of_dto
from session_runtime.application.ports.outbound.tools_port import ToolsPort


# Used by: `tools_link()`; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's tools port, answered by the engine's tools door: it maps the call (with the limits of its scope), calls the door and maps the answer.
class ToolsLinkAdapter(ToolsPort):
    """The runtime's tools port, answered by the engine's tools door: it maps the call (with the limits of its scope), calls the door and maps the answer. It holds no other
    logic: a tool outside the scope is refused by the engine and no server is called."""

    _door: ToolsAdapter

    def __init__(self, door: ToolsAdapter) -> None:
        self._door = door

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        tools = []
        for tool in self._door.list_tools(server_name):
            tools.append(tool_definition_of_dto(tool))
        return tools

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        answer = self._door.call_tool(
            engine_tool_call_of(
                tool_name,
                arguments,
                scope,
            ),
        )
        return tool_answer_of_dto(answer)
