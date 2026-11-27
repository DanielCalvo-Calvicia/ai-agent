from dataclasses import dataclass
from typing import Tuple


# Used by: `ConfigurationService`, `reload_result_of()`, `ConfigurationPort`, `ConfigurationAdapter`.
# Path: engine/application/catalog/configuration_service.py, engine/application/mappers/inbound/configuration/configuration_mappers.py,
# engine/application/ports/inbound/configuration_port.py, engine/infrastructure/inbound/session_runtime_link/routes/configuration_adapter.py,
# session_runtime/application/mappers/outbound/configuration/reload_result_mapper.py
# Used for: How a reload came out: `status` is `swapped`, `unchanged` or `refused`, `version` the one that is current after it, `reason` why it was refused
# (names of files, never their content) and the names that changed.
@dataclass(frozen=True)
class ReloadResultDTO:
    """How a reload came out: `status` is `swapped`, `unchanged` or `refused`, `version` the one that is current after it, `reason` why it was refused (names of files, never their
    content) and the names that changed. `dropped_versions` are the versions dropped while a pause still referred to them."""
    status: str
    version: int
    reason: str = ""
    profiles_added: Tuple[str, ...] = ()
    profiles_removed: Tuple[str, ...] = ()
    profiles_changed: Tuple[str, ...] = ()
    dropped_versions: Tuple[int, ...] = ()
