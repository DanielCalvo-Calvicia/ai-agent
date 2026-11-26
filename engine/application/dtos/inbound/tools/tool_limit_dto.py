from dataclasses import dataclass
from typing import Tuple


# Used by: `ToolCallRequestDTO`, `engine_tool_call_of()`; the tests also use it.
# Path: engine/application/dtos/inbound/tools/tool_call_request_dto.py, session_runtime/application/mappers/outbound/tools/tool_link_mappers.py
# Used for: Which tools ONE level allows (a profile, a flow, a step): whole servers and/or single tools (`server.tool` or a bare tool name).
@dataclass(frozen=True)
class ToolLimitDTO:
    """Which tools ONE level allows (a profile, a flow, a step): whole servers and/or single tools (`server.tool` or a bare tool name). A level that names nothing allows no tool;
    a level that sets no limit is not sent at all."""
    servers: Tuple[str, ...] = ()
    tools: Tuple[str, ...] = ()
