from dataclasses import dataclass
from typing import Optional, Tuple


# Used by: `ConfigurationDescriptionDTO`, `description_of()`.
# Path: engine/application/dtos/inbound/configuration/configuration_description_dto.py,
# engine/application/mappers/inbound/configuration/configuration_mappers.py
# Used for: What the engine says about an MCP server it can use: its name, how it is reached (`transport`), **the host name only** (no path, no query, no user
# info, no key; empty for a program that is not reached by address, or when the ...
@dataclass(frozen=True)
class McpServerDescriptionDTO:
    """What the engine says about an MCP server it can use: its name, how it is reached (`transport`), **the host name only** (no path, no query, no user info, no key; empty for a
    program that is not reached by address, or when the address is still a variable of the file), which of its tools may be used (None: every tool it lists) and how its jobs are
    followed. Plain data."""
    name: str
    transport: str
    host: str = ""
    allowed_tools: Optional[Tuple[str, ...]] = None
    job_protocol: str = ""
