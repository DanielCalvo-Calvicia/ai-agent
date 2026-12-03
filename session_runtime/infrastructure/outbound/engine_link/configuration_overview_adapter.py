from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO
from session_runtime.application.mappers.outbound.configuration.configuration_overview_mapper import overview_of
from session_runtime.application.ports.outbound.configuration_overview_port import ConfigurationOverviewPort


# Used by: `configuration_overview_link()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's overview port, answered by the engine's configuration door: it asks the description and maps it.
class ConfigurationOverviewLinkAdapter(ConfigurationOverviewPort):
    """The runtime's overview port, answered by the engine's configuration door: it asks the description and maps it. It holds no other logic."""

    _door: ConfigurationAdapter

    def __init__(self, door: ConfigurationAdapter) -> None:
        self._door = door

    def overview(self) -> ConfigurationOverviewDTO:
        return overview_of(self._door.describe())
