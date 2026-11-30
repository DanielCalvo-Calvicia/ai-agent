from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from engine.application.dtos.inbound.tools.tool_limit_dto import ToolLimitDTO


# Used by: `scope_of()`, `ToolsPort`, `ToolsService`, `ToolsAdapter`, `engine_tool_call_of()`; the tests also use it.
# Path: engine/application/mappers/inbound/tools/tool_mappers.py, engine/application/ports/inbound/tools_port.py,
# engine/application/services/tools/tools_service.py, engine/infrastructure/inbound/session_runtime_link/routes/tools_adapter.py,
# session_runtime/application/mappers/outbound/tools/tool_link_mappers.py
# Used for: ONE tool call: the tool, its arguments and the scope it may be called in (`limits`: one for each level that sets one, a tool is allowed when every
# limit allows it; none = no limit).
@dataclass(frozen=True)
class ToolCallRequestDTO:
    """ONE tool call: the tool, its arguments and the scope it may be called in (`limits`: one for each level that sets one, a tool is allowed when every limit allows it; none = no limit). A tool outside the scope is refused and no server is called."""
    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    limits: Tuple[ToolLimitDTO, ...] = ()
