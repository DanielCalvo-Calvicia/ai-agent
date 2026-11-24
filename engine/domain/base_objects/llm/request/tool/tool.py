from dataclasses import dataclass, field
from typing import Any, Dict, Mapping

from engine.domain.base_objects.llm.request.tool.value_objects.read_only import ReadOnly
from engine.domain.base_objects.llm.request.tool.value_objects.tool_description import ToolDescription
from engine.domain.base_objects.llm.request.tool.value_objects.tool_name import ToolName
from engine.domain.base_objects.llm.request.tool.value_objects.tool_parameters import ToolParameters


def _not_read_only() -> ReadOnly:
    return ReadOnly(False)


# Used by: `RequestBuilder`, `StepCaller`, `ActionAsker`, `OperatorAttempts`, `ScopedTools`, `ToolServers`, `McpToolsPort`, `Request`, `read_only_refusal()`,
# `resolve_tool_specs()` and 3 more; the tests also use it.
# Path: session_runtime/application/runtime/llm/request_builder.py, session_runtime/application/runtime/llm/step_caller.py, session_runtime/application/runtime/steps/code/action_asker.py,
# session_runtime/application/runtime/steps/code/operator_attempts.py, engine/application/services/tools/scoped_tools.py, engine/application/services/tools/tool_servers.py,
# engine/application/ports/outbound/mcp_tools_port.py, engine/domain/base_objects/llm/request/request.py and 5 more files
# Used for: What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing.
@dataclass(frozen=True)
class ToolDefinition:
    """What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing."""
    name: ToolName
    description: ToolDescription
    parameters: ToolParameters
    read_only: ReadOnly = field(default_factory=_not_read_only)

    @classmethod
    def of(cls, name: str, description: str, parameters: Mapping[str, Any], read_only: bool = False) -> "ToolDefinition":
        """A definition from plain values. A tool that says nothing about being read-only is not read-only."""
        return cls(
            ToolName(name),
            ToolDescription(description),
            ToolParameters(parameters),
            ReadOnly(read_only),
        )

    def to_openai_dict(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name.value,
                "description": self.description.value,
                "parameters": self.parameters.value,
            },
        }
