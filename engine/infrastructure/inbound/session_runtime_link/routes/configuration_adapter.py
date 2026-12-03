from typing import Optional

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.application.ports.inbound.configuration_port import ConfigurationPort


# Used by: `configuration_link()`, `configuration_overview_link()`, `new_configuration_adapter()`, `SessionRuntimeLinkHandler`, `ConfigurationLinkAdapter`,
# `ConfigurationOverviewLinkAdapter`; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py, composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# engine/infrastructure/inbound/session_runtime_link/session_runtime_link_handler.py,
# session_runtime/infrastructure/outbound/engine_link/configuration_adapter.py,
# session_runtime/infrastructure/outbound/engine_link/configuration_overview_adapter.py
# Used for: The door the runtime calls to know the configuration of the engine and to reload it.
class ConfigurationAdapter:
    """The door the runtime calls to know the configuration of the engine and to reload it. It receives the call and passes it to the port; it holds no logic."""

    _port: ConfigurationPort

    def __init__(self, port: ConfigurationPort) -> None:
        self._port = port

    def describe(self) -> ConfigurationDescriptionDTO:
        return self._port.describe_configuration()

    def reload(self) -> ReloadResultDTO:
        return self._port.reload_configuration()

    def current_snapshot(self) -> ConfigurationSnapshotDTO:
        return self._port.current_snapshot()

    def pin_snapshot(self, version: Optional[int] = None) -> ConfigurationSnapshotDTO:
        return self._port.pin_snapshot(version)

    def unpin_snapshot(self, version: int) -> None:
        self._port.unpin_snapshot(version)

    def snapshot_of_version(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        return self._port.snapshot_of_version(version)
