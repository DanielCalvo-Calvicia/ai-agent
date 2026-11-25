from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ToolLimitDTO:
    """Which tools ONE level allows (a profile, a flow, a step): whole servers and/or single tools (`server.tool` or a bare tool name). A level that names nothing allows no tool;
    a level that sets no limit is not sent at all."""
    servers: Tuple[str, ...] = ()
    tools: Tuple[str, ...] = ()
