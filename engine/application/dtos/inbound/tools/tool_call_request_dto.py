from dataclasses import dataclass, field
from typing import Any, Dict, Tuple


@dataclass(frozen=True)
class ToolCallRequestDTO:
    """ONE tool call: the tool, its arguments and the scope it may be called in (`allowed_servers`: the servers it may use, empty = no limit; `allowed_tools`: `server.tool` or bare
    tool names that are allowed). A tool outside the scope is refused and no server is called."""
    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    allowed_servers: Tuple[str, ...] = ()
    allowed_tools: Tuple[str, ...] = ()
