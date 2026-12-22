from dataclasses import dataclass
from typing import Any


# Used by: `DefinitionsService`, `PackedDefinitionsService`, `DefinitionsPort`, `DefinitionsAdapter`, `engine_definition_of()`; the tests also use it.
# Path: engine/application/catalog/definitions_service.py, engine/application/catalog/packed_definitions_service.py,
# engine/application/ports/inbound/definitions_port.py, engine/infrastructure/inbound/session_runtime_link/routes/definitions_adapter.py,
# session_runtime/application/mappers/outbound/definitions/definition_mappers.py
# Used for: One definition of the agent as plain data: its kind (`profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields` or
# `price_list`), its name and its content (a JSON object, or the text of a prompt).
@dataclass(frozen=True)
class DefinitionDTO:
    """One definition of the agent as plain data: its kind (`profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields` or `price_list`), its name and its content
    (a JSON object, or the text of a prompt). The content is what the file holds."""
    kind: str
    name: str
    content: Any
    create_only: bool = False      # true: refuse it when a definition of that name already exists (nothing is overwritten)
    pack: str = ""                 # the pack the definition belongs to (ADR-025); the price list belongs to none
