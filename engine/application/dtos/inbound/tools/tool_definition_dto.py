from dataclasses import dataclass, field
from typing import Any, Dict


# Used by: `tool_definition_dto_of()`, `ToolsPort`, `ToolsService`, `ToolsAdapter`, `tool_definition_of_dto()`.
# Path: engine/application/mappers/inbound/tools/tool_mappers.py, engine/application/ports/inbound/tools_port.py,
# engine/application/services/tools/tools_service.py, engine/infrastructure/inbound/session_runtime_link/routes/tools_adapter.py,
# session_runtime/application/mappers/outbound/tools/tool_link_mappers.py
# Used for: A tool a server offers: its name, what it does, the JSON schema of its parameters and whether the server marks it read-only.
@dataclass(frozen=True)
class ToolDefinitionDTO:
    """A tool a server offers: its name, what it does, the JSON schema of its parameters and whether the server marks it read-only."""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    read_only: bool = False
