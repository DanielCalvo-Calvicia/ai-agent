from dataclasses import dataclass
from typing import Any


# Used by: `engine_definition_of()`, `DefinitionsPort`, `ConfigurationAdminService`, `DefinitionsLinkAdapter`; the tests also use it.
# Path: session_runtime/application/mappers/outbound/definitions/definition_mappers.py, session_runtime/application/ports/outbound/definitions_port.py,
# session_runtime/application/runtime/configuration/configuration_admin_service.py, session_runtime/infrastructure/outbound/engine_link/definitions_adapter.py
# Used for: One definition of the agent as the runtime sends it to the engine: its kind, its name and its content (a JSON object, or the text of a prompt).
@dataclass(frozen=True)
class DefinitionDTO:
    """One definition of the agent as the runtime sends it to the engine: its kind, its name and its content (a JSON object, or the text of a prompt)."""
    kind: str
    name: str
    content: Any
    create_only: bool = False
    pack: str = ""            # the pack the definition belongs to (ADR-025); the price list belongs to none
