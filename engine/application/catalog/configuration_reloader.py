from shared_logging import get_logger

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.reload_outcome import ReloadOutcome
from engine.application.catalog.reload_status import ReloadStatus
from typing import Optional

from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import DEFAULT_PROFILE
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from engine.domain.operations.assembly.configuration_changes import configuration_change_between

logger = get_logger(__name__)


# Used by: `new_configuration_service()`, `ConfigurationService`, `DefinitionsService`.
# Path: composition_root/dependencies/engine/catalog_dependencies.py, engine/application/catalog/configuration_service.py,
# engine/application/catalog/definitions_service.py
# Used for: Loads and assembles the files again and, when the result can serve, swaps it in as the next snapshot.
class ConfigurationReloader:
    """Loads and assembles the files again and, when the result can serve, swaps it in as the next snapshot. A result where `default` cannot run is REFUSED and the old snapshot
    stays (Q14-8 A); any other profile with a problem is disabled and logged and the rest serve. When the new agent is the same as the current one nothing is swapped."""

    _assembler: AgentAssembler
    _source: ConfigSourcePort
    _catalog: ConfigurationCatalog
    _clock: Optional[ClockPort]

    def __init__(self, assembler: AgentAssembler, source: ConfigSourcePort, catalog: ConfigurationCatalog, clock: Optional[ClockPort] = None) -> None:
        self._assembler = assembler
        self._source = source
        self._catalog = catalog
        self._clock = clock

    def reload(self) -> ReloadOutcome:
        current = self._catalog.current()
        fingerprint = self._source.fingerprint()
        try:
            assembly = self._assembler.assemble()
        except Exception as error:
            logger.error(
                "Reload refused: the configuration could not be assembled",
                error_type=type(error).__name__,
            )
            return ReloadOutcome(
                ReloadStatus.REFUSED,
                current.version,
                reason=f"the configuration could not be assembled ({type(error).__name__})",
            )

        if not assembly.default_usable():
            files = []
            for key in assembly.configuration.report.problems:
                files.append(key.value)
            logger.error(
                "Reload refused: the default profile cannot run",
                count=len(files),
            )
            return ReloadOutcome(
                ReloadStatus.REFUSED,
                current.version,
                reason=f"the {DEFAULT_PROFILE!r} profile cannot run; files with a problem: {', '.join(sorted(files)) or 'none named'}",
            )

        change = configuration_change_between(current.assembly, assembly)
        if change.is_empty():
            return ReloadOutcome(
                ReloadStatus.UNCHANGED,
                current.version,
            )

        loaded_at = ""
        if self._clock is not None:
            loaded_at = self._clock.now().isoformat()
        snapshot = ConfigurationSnapshot(
            current.version + 1,
            assembly,
            fingerprint,
            loaded_at,
        )
        dropped = self._catalog.swap(snapshot)
        for name in assembly.configuration.disabled():
            logger.error("Profile disabled", profile=name)
        logger.info(
            "Configuration reloaded",
            version=snapshot.version,
            profiles_ready=len(assembly.configuration.profiles),
            count=len(dropped),
        )
        return ReloadOutcome(
            ReloadStatus.SWAPPED,
            snapshot.version,
            change=change,
            dropped_versions=dropped,
        )
