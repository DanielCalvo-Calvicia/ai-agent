from typing import List

from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO
from engine.application.ports.inbound.tools_port import ToolsPort


class ToolsAdapter:
    """The door the runtime calls to list and call tools. It checks that it was given a call and passes it to the port; a tool outside the scope of the call is refused there."""

    _port: ToolsPort

    def __init__(self, port: ToolsPort) -> None:
        self._port = port

    def list_tools(self, server_name: str) -> List[ToolDefinitionDTO]:
        return self._port.list_tools(server_name)

    def call_tool(self, request: ToolCallRequestDTO) -> ToolAnswerDTO:
        if not isinstance(request, ToolCallRequestDTO):
            raise TypeError("A tool call is a ToolCallRequestDTO.")
        return self._port.call_tool(request)
