from shared_logging import get_logger

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.assembly.pack_assembler import PackAssembler
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.reload_outcome import ReloadOutcome
from engine.application.catalog.reload_status import ReloadStatus
from typing import Optional

from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import DEFAULT_PROFILE
from engine.domain.base_objects.pack.value_objects.pack_name import DEFAULT_PACK
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from engine.domain.operations.assembly.configuration_changes import configuration_change_between, packed_change_between

logger = get_logger(__name__)


# Used by: `new_configuration_service()`, `ConfigurationService`, `DefinitionsService`, `PackedDefinitionsService`.
# Path: composition_root/dependencies/engine/catalog_dependencies.py, engine/application/catalog/configuration_service.py,
# engine/application/catalog/definitions_service.py, engine/application/catalog/packed_definitions_service.py
# Used for: Loads and assembles the files again and, when the result can serve, swaps it in as the next snapshot.
class ConfigurationReloader:
    """Loads and assembles the files again and, when the result can serve, swaps it in as the next snapshot. A result where `default` cannot run is REFUSED and the old snapshot
    stays (Q14-8 A); any other profile with a problem is disabled and logged and the rest serve. When the new agent is the same as the current one nothing is swapped."""

    _assembler: AgentAssembler
    _source: ConfigSourcePort
    _catalog: ConfigurationCatalog
    _clock: Optional[ClockPort]
    _packs: Optional[PackAssembler]

    def __init__(self, assembler: AgentAssembler, source: ConfigSourcePort, catalog: ConfigurationCatalog, clock: Optional[ClockPort] = None,
                 packs: Optional[PackAssembler] = None) -> None:
        self._assembler = assembler
        self._source = source
        self._catalog = catalog
        self._clock = clock
        self._packs = packs

    def reload(self) -> ReloadOutcome:
        current = self._catalog.current()
        if self._packs is not None and self._packs.in_use():
            return self._reload_packs(current)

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

    def _reload_packs(self, current: ConfigurationSnapshot) -> ReloadOutcome:
        """The reload when there is a packs folder (ADR-025): every pack is assembled on its own; a broken pack, or no usable `default`, REFUSES it and the running snapshot stays;
        otherwise the next snapshot holds the assembly of each pack. The change is by public name (`<pack>-<profile>`). The reason names the keys (`packs/<pack>/<kind>/<name>`),
        never the text of a file."""
        try:
            packed = self._packs.assemble()
        except Exception as error:
            logger.error(
                "Reload refused: the packs could not be assembled",
                error_type=type(error).__name__,
            )
            return ReloadOutcome(
                ReloadStatus.REFUSED,
                current.version,
                reason=f"the packs could not be assembled ({type(error).__name__})",
            )
        if not packed.is_usable():
            keys = sorted(packed.problems)
            logger.error(
                "Reload refused: a pack is broken",
                count=len(keys),
            )
            return ReloadOutcome(
                ReloadStatus.REFUSED,
                current.version,
                reason=f"a pack is broken or the pack {DEFAULT_PACK!r} cannot run; problems: {', '.join(keys) or 'none named'}",
            )
        before = current.packed
        if before is None:
            before = PackedAssembly()
        change = packed_change_between(before, packed)
        if change.is_empty() and current.packed is not None:
            return ReloadOutcome(
                ReloadStatus.UNCHANGED,
                current.version,
            )
        loaded_at = ""
        if self._clock is not None:
            loaded_at = self._clock.now().isoformat()
        snapshot = ConfigurationSnapshot(
            current.version + 1,
            packed.merged_assembly(),
            self._packs.fingerprint(),
            loaded_at,
            packed,
        )
        dropped = self._catalog.swap(snapshot)
        logger.info(
            "Configuration reloaded",
            version=snapshot.version,
            profiles_ready=len(packed.public_profiles()),
            count=len(dropped),
        )
        return ReloadOutcome(
            ReloadStatus.SWAPPED,
            snapshot.version,
            change=change,
            dropped_versions=dropped,
        )
