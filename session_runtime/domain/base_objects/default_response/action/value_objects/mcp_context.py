from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_parameters import McpParameters
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_server_id import McpServerId
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_tool_name import McpToolName


def _stripped(text: Any) -> Any:
    if isinstance(text, str):
        return text.strip()
    return text


# Used by: `Action`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py
# Used for: the field `action.mcp_context` of the answer schema the models write.
@dataclass(frozen=True)
class McpContext:
    """schema: action.mcp_context. The tool a tool-call action calls: the server, the tool and its arguments. All three are required here
    (an action that lacks one has no McpContext at all), and the names have no blanks at their ends."""
    server_id: McpServerId
    tool_name: McpToolName
    parameters: McpParameters

    @classmethod
    def of(cls, server_id: str, tool_name: str, parameters: Mapping[str, Any]) -> "McpContext":
        return cls(
            McpServerId(_stripped(server_id)),
            McpToolName(_stripped(tool_name)),
            McpParameters(parameters),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "server_id": self.server_id.value,
            "tool_name": self.tool_name.value,
            "parameters": dict(self.parameters.value),
        }
