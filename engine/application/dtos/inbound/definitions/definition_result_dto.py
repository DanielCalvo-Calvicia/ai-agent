from dataclasses import dataclass
from typing import Optional, Tuple


# Used by: `DefinitionsService`, `PackedDefinitionsService`, `DefinitionsPort`, `DefinitionsAdapter`, `definition_result_of()`.
# Path: engine/application/catalog/definitions_service.py, engine/application/catalog/packed_definitions_service.py,
# engine/application/ports/inbound/definitions_port.py, engine/infrastructure/inbound/session_runtime_link/routes/definitions_adapter.py,
# session_runtime/application/mappers/outbound/definitions/definition_mappers.py
# Used for: What asking to add, change, remove, read or list a definition came to: `outcome` is `written`, `removed`, `found`, `listed`, `refused` (it did not
# validate, nothing changed: `problems` say why), `exists` (create-only and the name ...
@dataclass(frozen=True)
class DefinitionResultDTO:
    """What asking to add, change, remove, read or list a definition came to: `outcome` is `written`, `removed`, `found`, `listed`, `refused` (it did not validate, nothing changed:
    `problems` say why), `exists` (create-only and the name is taken: nothing changed), `dependents`, `not_found` or `unknown_kind`; `version` is the version of the configuration after it; `names` are the names listed and `content` the definition read (or none)."""
    accepted: bool
    outcome: str
    version: int
    message: str = ""
    problems: Tuple[str, ...] = ()
    names: Tuple[str, ...] = ()
    content: Optional[object] = None
