from dataclasses import dataclass
from typing import Tuple


# Used by: `reload_result_of()`, `ConfigurationPort`, `ConfigurationLinkAdapter`; the tests also use it.
# Path: session_runtime/application/mappers/outbound/configuration/reload_result_mapper.py, session_runtime/application/ports/outbound/configuration_port.py,
# session_runtime/infrastructure/outbound/engine_link/configuration_adapter.py
# Used for: How a reload of the configuration came out, as the runtime holds it: `swapped`, `unchanged` or `refused`, the version that is current after it, why
# it was refused and the profiles that were added, removed or changed.
@dataclass(frozen=True)
class ReloadResultDTO:
    """How a reload of the configuration came out, as the runtime holds it: `swapped`, `unchanged` or `refused`, the version that is current after it, why it was refused and
    the profiles that were added, removed or changed."""
    status: str
    version: int
    reason: str = ""
    profiles_added: Tuple[str, ...] = ()
    profiles_removed: Tuple[str, ...] = ()
    profiles_changed: Tuple[str, ...] = ()
