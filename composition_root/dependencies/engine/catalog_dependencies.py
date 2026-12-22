from typing import Optional

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.assembly.pack_assembler import PackAssembler
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.candidate_assembly import CandidateAssembly
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.catalog.definitions_service import DefinitionsService
from engine.application.catalog.packed_definitions_service import PackedDefinitionsService
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


def new_catalog(first_assembly: AssemblyResult, fingerprint: str, loaded_at: str = "", packed: Optional[PackedAssembly] = None) -> ConfigurationCatalog:
    """The catalog of snapshots, holding the assembly made at start as version 1 (with the assembly of each pack when the service runs on packs)."""
    return ConfigurationCatalog(
        ConfigurationSnapshot(
            1,
            first_assembly,
            fingerprint,
            loaded_at,
            packed,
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


def new_configuration_service(assembler: AgentAssembler, source: ConfigSourcePort, catalog: ConfigurationCatalog, clock: Optional[ClockPort] = None,
                              packs: Optional[PackAssembler] = None) -> ConfigurationService:
    """The configuration door of the engine: the catalog and the reloader that feeds it."""
    return ConfigurationService(
        catalog,
        ConfigurationReloader(
            assembler,
            source,
            catalog,
            clock,
            packs,
        ),
    )


def new_definitions_service(source: ConfigSourcePort, resources: ResourcePort, known_names: KnownNames, configuration: ConfigurationService,
                            packs: Optional[PackSourcePort] = None) -> PackedDefinitionsService:
    """The service that adds, changes and removes definitions while the service runs: it checks a change with the same assembly as the start, over the catalog of the configuration. The
    definitions of a pack go through the pack's own source (ADR-025); the price list, and everything while the service runs on the flat `resources/`, through `source`."""
    return PackedDefinitionsService(
        DefinitionsService(
            source,
            CandidateAssembly(
                resources,
                known_names,
            ),
            configuration.catalog,
            configuration.reloader,
        ),
        packs,
        configuration.catalog,
        configuration.reloader,
        known_names,
    )
