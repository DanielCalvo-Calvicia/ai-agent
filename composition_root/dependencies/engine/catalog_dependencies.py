from typing import Optional

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.candidate_assembly import CandidateAssembly
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.catalog.definitions_service import DefinitionsService
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


def new_catalog(first_assembly: AssemblyResult, fingerprint: str, loaded_at: str = "") -> ConfigurationCatalog:
    """The catalog of snapshots, holding the assembly made at start as version 1."""
    return ConfigurationCatalog(
        ConfigurationSnapshot(
            1,
            first_assembly,
            fingerprint,
            loaded_at,
        ),
    )


def new_fixed_configuration_service(assembly: AssemblyResult) -> ConfigurationService:
    """A configuration door over ONE assembly that never changes (it cannot reload): what a caller with no files to watch gets."""
    return ConfigurationService(
        new_catalog(
            assembly,
            "",
        ),
        None,
    )


def new_configuration_service(assembler: AgentAssembler, source: ConfigSourcePort, catalog: ConfigurationCatalog, clock: Optional[ClockPort] = None) -> ConfigurationService:
    """The configuration door of the engine: the catalog and the reloader that feeds it."""
    return ConfigurationService(
        catalog,
        ConfigurationReloader(
            assembler,
            source,
            catalog,
            clock,
        ),
    )


def new_definitions_service(source: ConfigSourcePort, resources: ResourcePort, known_names: KnownNames, configuration: ConfigurationService) -> DefinitionsService:
    """The service that adds, changes and removes definitions while the service runs: it checks a change with the same assembly as the start, over the catalog of the configuration."""
    return DefinitionsService(
        source,
        CandidateAssembly(
            resources,
            known_names,
        ),
        configuration.catalog,
        configuration.reloader,
    )
