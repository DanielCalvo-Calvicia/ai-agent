from dataclasses import dataclass
from typing import Optional, Tuple


# Used by: `ConfigurationOverviewDTO`, `overview_of()`.
# Path: session_runtime/application/dtos/outbound/configuration/configuration_overview_dto.py,
# session_runtime/application/mappers/outbound/configuration/configuration_overview_mapper.py
# Used for: An MCP server as the dashboard shows it: its name, how it is reached, **the host name only**, which of its tools may be used (None: every tool it
# lists) and how its jobs are followed.
@dataclass(frozen=True)
class McpServerSummaryDTO:
    """An MCP server as the dashboard shows it: its name, how it is reached, **the host name only**, which of its tools may be used (None: every tool it lists) and how its jobs are
    followed."""
    name: str
    transport: str
    host: str = ""
    allowed_tools: Optional[Tuple[str, ...]] = None
    job_protocol: str = ""
