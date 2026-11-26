from typing import List

from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO
from engine.application.mappers.inbound.tools.tool_mappers import scope_of, tool_answer_dto_of, tool_definition_dto_of
from engine.application.ports.inbound.tools_port import ToolsPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


# Used by: `new_tools_adapter()`; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py
# Used for: The tools door: lists the tools of a server and calls one inside the scope the request names.
class ToolsService(ToolsPort):
    """The tools door: lists the tools of a server and calls one inside the scope the request names. It does the work through the MCP port and adds nothing: a tool outside the
    scope is refused there and no server is called."""

    _tools: McpToolsPort

    def __init__(self, tools: McpToolsPort) -> None:
        self._tools = tools

    def list_tools(self, server_name: str) -> List[ToolDefinitionDTO]:
        definitions = []
        for tool in self._tools.list_tools(server_name):
            definitions.append(tool_definition_dto_of(tool))
        return definitions

    def call_tool(self, request: ToolCallRequestDTO) -> ToolAnswerDTO:
        answer = self._tools.call_tool(
            request.tool_name,
            dict(request.arguments),
            scope=scope_of(request),
        )
        return tool_answer_dto_of(answer)
