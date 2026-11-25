from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.application.mappers.inbound.configuration.configuration_mappers import description_of, reload_result_of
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

    def reload(self) -> ReloadOutcome:
        """Loads and assembles the files again; a result that can serve becomes the current snapshot, anything else is refused and the current one stays."""
        return self._reloader.reload()
