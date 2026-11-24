from typing import List, Optional, Sequence

from engine.application.dtos.outbound.llm import ToolDefinition
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.infrastructure.outbound.llm.shared.tools.handlers import handler_for
from engine.infrastructure.outbound.llm.shared.tools.spec import ToolSpec


def resolve_tool_specs(definitions: Sequence[ToolDefinition], tools: Optional[McpToolsPort]) -> List[ToolSpec]:
    """The tools the model is told about (`Request.tools`, already limited by the scope of the step) as `ToolSpec`s whose handler runs through the tools port of the call.
    The old resolver expanded 'server descriptors' with a scope through a global executor; the request is plain domain data now (D7)."""
    return [ToolSpec(
        name=definition.name.value,
        description=definition.description.value,
        parameters=dict(definition.parameters.value),
        handler=handler_for(tools, definition.name.value),
    ) for definition in definitions]
