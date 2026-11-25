from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


def new_catalog(first_assembly: AssemblyResult, fingerprint: str) -> ConfigurationCatalog:
    """The catalog of snapshots, holding the assembly made at start as version 1."""
    return ConfigurationCatalog(
        ConfigurationSnapshot(
            1,
            first_assembly,
            fingerprint,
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


def new_configuration_service(assembler: AgentAssembler, source: ConfigSourcePort, catalog: ConfigurationCatalog) -> ConfigurationService:
    """The configuration door of the engine: the catalog and the reloader that feeds it."""
    return ConfigurationService(
        catalog,
        ConfigurationReloader(
            assembler,
            source,
            catalog,
        ),
    )
