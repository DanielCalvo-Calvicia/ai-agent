from dataclasses import dataclass
from typing import Any, List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit


# Used by: `scope_of()`, `McpToolsPort`, `MCPToolExecutor`, `_refusal()`, `engine_tool_call_of()`, `ToolsPort`, `ScopedTools`, `TracingTools`, `ToolScopes`,
# `ToolsLinkAdapter`; the tests also use it.
# Path: engine/application/mappers/inbound/tools/tool_mappers.py, engine/application/ports/outbound/mcp_tools_port.py,
# engine/infrastructure/outbound/mcp/execution/tool_executor.py, session_runtime/application/mappers/outbound/tools/tool_link_mappers.py,
# session_runtime/application/ports/outbound/tools_port.py, session_runtime/application/runtime/tools/scoped_tools.py,
# session_runtime/application/runtime/trace/tracing_tools.py, session_runtime/application/selector/tool_scopes.py and 1 more files
# Used for: The limits that apply to a step, one per level that is set.
@dataclass(frozen=True)
class ToolScope:
    """The limits that apply to a step, one per level that is set. A tool is allowed when every limit allows it; no limit at all allows every tool."""
    limits: Tuple[ToolLimit, ...] = ()

    def __post_init__(self) -> None:
        limits = tuple(self.limits)
        if not all(isinstance(limit, ToolLimit) for limit in limits):
            raise InvalidValue("A tool scope is made of tool limits.")
        object.__setattr__(self, "limits", limits)

    @classmethod
    def of(cls, *definitions: Optional[Mapping[str, Any]]) -> "ToolScope":
        """From the `tools` object of each level, `None` where a level sets nothing (that level adds no limit)."""
        limits: List[ToolLimit] = []
        for definition in definitions:
            if isinstance(definition, Mapping):
                limits.append(ToolLimit.of(definition))
        return cls(tuple(limits))

    @property
    def unlimited(self) -> bool:
        return not self.limits

    def allows(self, server: str, tool: str) -> bool:
        return all(limit.allows(server, tool) for limit in self.limits)

    def may_use(self, server: str) -> bool:
        return all(limit.may_use(server) for limit in self.limits)
