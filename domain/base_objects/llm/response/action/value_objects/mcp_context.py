from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.response.action.value_objects.mcp_parameters import McpParameters
from domain.base_objects.llm.response.action.value_objects.mcp_server_id import McpServerId
from domain.base_objects.llm.response.action.value_objects.mcp_tool_name import McpToolName


@dataclass(frozen=True)
class McpContext:
    """schema: action.mcp_context. The tool a tool-call action calls: the server, the tool and its arguments. All three are required here
    (an action that lacks one has no McpContext at all), and the names have no blanks at their ends."""
    server_id: McpServerId
    tool_name: McpToolName
    parameters: McpParameters

    @classmethod
    def of(cls, server_id: str, tool_name: str, parameters: Mapping[str, Any]) -> "McpContext":
        strip = lambda text: text.strip() if isinstance(text, str) else text
        return cls(McpServerId(strip(server_id)), McpToolName(strip(tool_name)), McpParameters(parameters))

    def to_dict(self) -> Dict[str, Any]:
        return {"server_id": self.server_id.value, "tool_name": self.tool_name.value, "parameters": dict(self.parameters.value)}
