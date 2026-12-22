from typing import Optional

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.assembly_dependencies import new_assembler
from composition_root.dependencies.engine.catalog_dependencies import new_catalog, new_configuration_service
from composition_root.dependencies.engine.watcher_dependencies import new_config_watcher
from engine.application.assembly.pack_assembler import PackAssembler
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.services.settings.agent_settings import AgentSettings
from engine.infrastructure.inbound.config_watch.config_watch_handler import ConfigWatchHandler
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly


def assemble_configuration(platform: PlatformContainer, known_names: KnownNames) -> AssemblyResult:
    """Assembles the whole agent from the files once, at start: every profile, flow, step declaration and model set, checked (the names a declaration may use are `known_names`, given by the runtime), with the report of what was wrong."""
    assembler = new_assembler(platform.config_source, platform.resources, known_names)
    return assembler.assemble()


def pack_assembler(platform: PlatformContainer, known_names: KnownNames) -> Optional[PackAssembler]:
    """The assembly of the packs (ADR-025); None when the platform has no pack source (a test that built its platform by hand)."""
    if platform.pack_source is None:
        return None
    return PackAssembler(
        platform.pack_source,
        known_names,
        platform.settings,
    )


def configuration_service(platform: PlatformContainer, known_names: KnownNames, first_assembly: AssemblyResult, packed: Optional[PackedAssembly] = None) -> ConfigurationService:
    """The configuration door of the engine: the assembly made at start is version 1, and a reload assembles the files again with the same names the runtime can run. When the
    service runs on packs (`packed` given, ADR-025) the first snapshot holds the assembly of each pack and its fingerprint is the packs'."""
    assembler = new_assembler(platform.config_source, platform.resources, known_names)
    fingerprint = platform.config_source.fingerprint()
    if packed is not None and platform.pack_source is not None:
        fingerprint = platform.pack_source.fingerprint()
    catalog = new_catalog(
        first_assembly,
        fingerprint,
        platform.clock.now().isoformat(),
        packed,
    )
    return new_configuration_service(
        assembler,
        platform.config_source,
        catalog,
        platform.clock,
        pack_assembler(
            platform,
            known_names,
        ),
    )


def config_watcher(platform: PlatformContainer, service: ConfigurationService, on_packs: bool = False) -> Optional[ConfigWatchHandler]:
    """The watcher of the configuration files (of the packs when the service runs on them); None unless `AI_AGENT_WATCH_CONFIG=1`."""
    source = platform.config_source
    if on_packs and platform.pack_source is not None:
        source = platform.pack_source
    return new_config_watcher(
        source,
        service,
        AgentSettings(platform.settings),
    )
