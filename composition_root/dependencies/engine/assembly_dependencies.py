from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames


def new_assembler(config_source: ConfigSourcePort, resources: ResourcePort, known_names: KnownNames) -> AgentAssembler:
    """The assembly of the agent: loads every file through the configuration port, reads the prompts, checks that the schema files exist and that a declaration names only
    what the runtime can run (`known_names`)."""
    return AgentAssembler(
        ConfigLoader(config_source),
        PromptReader(config_source),
        FileExistenceCheck(resources),
        known_names,
    )
