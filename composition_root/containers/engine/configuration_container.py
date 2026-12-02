from typing import Optional

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.assembly_dependencies import new_assembler
from composition_root.dependencies.engine.catalog_dependencies import new_catalog, new_configuration_service
from composition_root.dependencies.engine.watcher_dependencies import new_config_watcher
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.services.settings.agent_settings import AgentSettings
from engine.infrastructure.inbound.config_watch.config_watch_handler import ConfigWatchHandler
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames


def assemble_configuration(platform: PlatformContainer, known_names: KnownNames) -> AssemblyResult:
    """Assembles the whole agent from the files once, at start: every profile, flow, step declaration and model set, checked (the names a declaration may use are `known_names`, given by the runtime), with the report of what was wrong."""
    assembler = new_assembler(platform.config_source, platform.resources, known_names)
    return assembler.assemble()


def configuration_service(platform: PlatformContainer, known_names: KnownNames, first_assembly: AssemblyResult) -> ConfigurationService:
    """The configuration door of the engine: the assembly made at start is version 1, and a reload assembles the files again with the same names the runtime can run."""
    assembler = new_assembler(platform.config_source, platform.resources, known_names)
    catalog = new_catalog(
        first_assembly,
        platform.config_source.fingerprint(),
        platform.clock.now().isoformat(),
    )
    return new_configuration_service(
        assembler,
        platform.config_source,
        catalog,
        platform.clock,
    )


def config_watcher(platform: PlatformContainer, service: ConfigurationService) -> Optional[ConfigWatchHandler]:
    """The watcher of the configuration files; None unless `AI_AGENT_WATCH_CONFIG=1`."""
    return new_config_watcher(
        platform.config_source,
        service,
        AgentSettings(platform.settings),
    )
