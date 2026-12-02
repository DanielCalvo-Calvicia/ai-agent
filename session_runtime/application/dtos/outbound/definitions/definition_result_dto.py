from dataclasses import dataclass
from typing import Any, Optional, Tuple


# Used by: `definition_result_of()`, `DefinitionsPort`, `ConfigurationAdminService`, `DefinitionsLinkAdapter`; the tests also use it.
# Path: session_runtime/application/mappers/outbound/definitions/definition_mappers.py, session_runtime/application/ports/outbound/definitions_port.py,
# session_runtime/application/runtime/configuration/configuration_admin_service.py, session_runtime/infrastructure/outbound/engine_link/definitions_adapter.py
# Used for: What the engine answered to a request about a definition: whether it was accepted, how it came out (`written`, `removed`, `found`, `listed`,
# `refused`, `exists`, `dependents`, `not_found` or `unknown_kind`), the version of the ...
@dataclass(frozen=True)
class DefinitionResultDTO:
    """What the engine answered to a request about a definition: whether it was accepted, how it came out (`written`, `removed`, `found`, `listed`, `refused`, `exists`, `dependents`, `not_found` or
    `unknown_kind`), the version of the configuration after it, why it was refused, and the names listed or the content read."""
    accepted: bool
    outcome: str
    version: int
    message: str = ""
    problems: Tuple[str, ...] = ()
    names: Tuple[str, ...] = ()
    content: Optional[Any] = None
