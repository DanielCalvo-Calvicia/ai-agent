from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames


# Used by: `new_definitions_service()`, `DefinitionsService`, `PackedDefinitionsService`.
# Path: composition_root/dependencies/engine/catalog_dependencies.py, engine/application/catalog/definitions_service.py,
# engine/application/catalog/packed_definitions_service.py
# Used for: Assembles the agent over a configuration source that is not the real one (a candidate: the real one with a definition changed in memory), with the
# same checks as the assembly at start: the same readers, the same files that must ...
class CandidateAssembly:
    """Assembles the agent over a configuration source that is not the real one (a candidate: the real one with a definition changed in memory), with the same checks as the
    assembly at start: the same readers, the same files that must exist and the same names the runtime can run."""

    _resources: ResourcePort
    _known_names: KnownNames

    def __init__(self, resources: ResourcePort, known_names: KnownNames) -> None:
        self._resources = resources
        self._known_names = known_names

    def assemble(self, source: ConfigSourcePort) -> AssemblyResult:
        return AgentAssembler(
            ConfigLoader(source),
            PromptReader(source),
            FileExistenceCheck(self._resources),
            self._known_names,
        ).assemble()
