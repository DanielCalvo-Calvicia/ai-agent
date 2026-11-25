from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader


def new_assembler(config_source: ConfigSourcePort, resources: ResourcePort) -> AgentAssembler:
    """The assembly of the agent: loads every file through the configuration port, reads the prompts and checks that the schema files exist."""
    return AgentAssembler(
        ConfigLoader(config_source),
        PromptReader(config_source),
        FileExistenceCheck(resources),
    )
