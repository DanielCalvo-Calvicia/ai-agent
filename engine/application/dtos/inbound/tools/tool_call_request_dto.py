from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from engine.application.dtos.inbound.tools.tool_limit_dto import ToolLimitDTO


@dataclass(frozen=True)
class ToolCallRequestDTO:
    """ONE tool call: the tool, its arguments and the scope it may be called in (`limits`: one for each level that sets one, a tool is allowed when every limit allows it; none = no limit). A tool outside the scope is refused and no server is called."""
    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    limits: Tuple[ToolLimitDTO, ...] = ()
