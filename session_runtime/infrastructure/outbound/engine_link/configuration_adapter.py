from typing import Optional

from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.dtos.outbound.configuration.reload_result_dto import ReloadResultDTO
from session_runtime.application.mappers.outbound.configuration.configuration_snapshot_mapper import snapshot_of
from session_runtime.application.mappers.outbound.configuration.reload_result_mapper import reload_result_of
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort


# Used by: `configuration_link()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's configuration port, answered by the engine's configuration door: it asks and maps the snapshot.
class ConfigurationLinkAdapter(ConfigurationPort):
    """The runtime's configuration port, answered by the engine's configuration door: it asks and maps the snapshot. It holds no other logic."""

    _door: ConfigurationAdapter

    def __init__(self, door: ConfigurationAdapter) -> None:
        self._door = door

    def current(self) -> ConfigurationSnapshotDTO:
        return snapshot_of(self._door.current_snapshot())

    def pin(self, version: Optional[int] = None) -> ConfigurationSnapshotDTO:
        return snapshot_of(self._door.pin_snapshot(version))

    def unpin(self, version: int) -> None:
        self._door.unpin_snapshot(version)

    def snapshot(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        engine_snapshot = self._door.snapshot_of_version(version)
        if engine_snapshot is None:
            return None
        return snapshot_of(engine_snapshot)

    def reload(self) -> ReloadResultDTO:
        return reload_result_of(self._door.reload())
