from dataclasses import dataclass, field
from typing import Any, Dict, Mapping

from domain.base_objects.llm.request.tool.value_objects.read_only import ReadOnly
from domain.base_objects.llm.request.tool.value_objects.tool_description import ToolDescription
from domain.base_objects.llm.request.tool.value_objects.tool_name import ToolName
from domain.base_objects.llm.request.tool.value_objects.tool_parameters import ToolParameters


@dataclass(frozen=True)
class ToolDefinition:
    """What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing."""
    name: ToolName
    description: ToolDescription
    parameters: ToolParameters
    read_only: ReadOnly = field(default_factory=lambda: ReadOnly(False))

    @classmethod
    def of(cls, name: str, description: str, parameters: Mapping[str, Any], read_only: bool = False) -> "ToolDefinition":
        """A definition from plain values. A tool that says nothing about being read-only is not read-only."""
        return cls(ToolName(name), ToolDescription(description), ToolParameters(parameters), ReadOnly(read_only))

    def to_openai_dict(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name.value,
                "description": self.description.value,
                "parameters": self.parameters.value,
            },
        }
