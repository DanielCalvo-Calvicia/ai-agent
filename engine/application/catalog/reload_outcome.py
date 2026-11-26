from dataclasses import dataclass
from typing import Optional, Tuple

from engine.application.catalog.reload_status import ReloadStatus
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange


# Used by: `ConfigurationReloader`, `ConfigurationService`.
# Path: engine/application/catalog/configuration_reloader.py, engine/application/catalog/configuration_service.py
# Used for: What a reload came to: its status, the version that is current after it, what changed (when it swapped), why it was refused (the names of the files
# with a problem, never their content) and the versions dropped while a pause still ...
@dataclass(frozen=True)
class ReloadOutcome:
    """What a reload came to: its status, the version that is current after it, what changed (when it swapped), why it was refused (the names of the files with a problem, never
    their content) and the versions dropped while a pause still referred to them."""
    status: ReloadStatus
    version: int
    change: Optional[ConfigurationChange] = None
    reason: str = ""
    dropped_versions: Tuple[int, ...] = ()
