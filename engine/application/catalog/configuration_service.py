from typing import Optional

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.application.mappers.inbound.configuration.configuration_mappers import description_of, reload_result_of, snapshot_dto_of
from engine.application.ports.inbound.configuration_port import ConfigurationPort
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.reload_outcome import ReloadOutcome
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


class ConfigurationService(ConfigurationPort):
    """The first version of the engine's configuration door: the current snapshot, its version and the reload. Whoever needs the configuration of the agent asks here; nobody
    else holds one."""

    _catalog: ConfigurationCatalog
    _reloader: ConfigurationReloader

    def __init__(self, catalog: ConfigurationCatalog, reloader: ConfigurationReloader) -> None:
        self._catalog = catalog
        self._reloader = reloader

    @property
    def catalog(self) -> ConfigurationCatalog:
        return self._catalog

    @property
    def reloader(self) -> ConfigurationReloader:
        return self._reloader

    def current(self) -> ConfigurationSnapshot:
        return self._catalog.current()

    def version(self) -> int:
        return self._catalog.current().version

    def describe_configuration(self) -> ConfigurationDescriptionDTO:
        return description_of(self._catalog.current())

    def reload_configuration(self) -> ReloadResultDTO:
        outcome = self._reloader.reload()
        return reload_result_of(
            outcome.status.value,
            outcome.version,
            outcome.reason,
            outcome.change,
            outcome.dropped_versions,
        )

    def current_snapshot(self) -> ConfigurationSnapshotDTO:
        return snapshot_dto_of(self._catalog.current())

    def pin_snapshot(self, version: Optional[int] = None) -> ConfigurationSnapshotDTO:
        return snapshot_dto_of(self._catalog.pin(version))

    def unpin_snapshot(self, version: int) -> None:
        self._catalog.unpin(version)

    def snapshot_of_version(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        snapshot = self._catalog.get(version)
        if snapshot is None:
            return None
        return snapshot_dto_of(snapshot)

    def reload(self) -> ReloadOutcome:
        """Loads and assembles the files again; a result that can serve becomes the current snapshot, anything else is refused and the current one stays."""
        return self._reloader.reload()
