from dataclasses import dataclass
from typing import Tuple

from engine.application.dtos.inbound.configuration.mcp_server_description_dto import McpServerDescriptionDTO


# Used by: `ConfigurationService`, `description_of()`, `ConfigurationPort`, `ConfigurationAdapter`, `overview_of()`.
# Path: engine/application/catalog/configuration_service.py, engine/application/mappers/inbound/configuration/configuration_mappers.py,
# engine/application/ports/inbound/configuration_port.py, engine/infrastructure/inbound/session_runtime_link/routes/configuration_adapter.py,
# session_runtime/application/mappers/outbound/configuration/configuration_overview_mapper.py
# Used for: What the engine says about its current configuration: the version, the fingerprint of the files it was read from and the names of what can run, plus
# the profiles that were disabled.
@dataclass(frozen=True)
class ConfigurationDescriptionDTO:
    """What the engine says about its current configuration: the version, the fingerprint of the files it was read from and the names of what can run, plus the profiles that
    were disabled. Plain data: it holds no declaration, only names."""
    version: int
    fingerprint: str
    profiles: Tuple[str, ...] = ()
    flows: Tuple[str, ...] = ()
    steps: Tuple[str, ...] = ()
    disabled_profiles: Tuple[str, ...] = ()
    loaded_at: str = ""
    kept_versions: Tuple[int, ...] = ()
    pinned: Tuple[Tuple[int, int], ...] = ()
    disabled_reasons: Tuple[Tuple[str, str], ...] = ()
    problems: int = 0
    mcp_servers: Tuple[McpServerDescriptionDTO, ...] = ()
    mcp_errors: Tuple[str, ...] = ()
