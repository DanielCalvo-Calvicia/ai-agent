from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.reload_outcome import ReloadOutcome
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


class ConfigurationService:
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

    def reload(self) -> ReloadOutcome:
        """Loads and assembles the files again; a result that can serve becomes the current snapshot, anything else is refused and the current one stays."""
        return self._reloader.reload()
