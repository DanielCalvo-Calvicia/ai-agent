from typing import Any, List, Optional, Sequence

from ai_sdk.tool import Tool

from engine.application.dtos.outbound.llm import ToolDefinition
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.infrastructure.outbound.llm.shared.tools.resolver import resolve_tool_specs
from engine.infrastructure.outbound.llm.shared.tools.spec import ToolSpec


def resolve_tools(definitions: Sequence[ToolDefinition], tools: Optional[McpToolsPort]) -> List[Any]:
    """The tools of a request as ai_sdk Tools."""
    return [_to_sdk_tool(spec) for spec in resolve_tool_specs(definitions, tools)]


def _to_sdk_tool(spec: ToolSpec) -> Tool:
    return Tool(
        name=spec.name,
        description=spec.description,
        parameters=spec.parameters,
        handler=spec.handler,
    )
