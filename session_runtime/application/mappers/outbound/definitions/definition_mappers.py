"""The definitions the runtime sends to the engine and what comes back, as the runtime's own plain data."""
from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO as EngineDefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO as EngineDefinitionResultDTO
from session_runtime.application.dtos.outbound.definitions.definition_dto import DefinitionDTO
from session_runtime.application.dtos.outbound.definitions.definition_result_dto import DefinitionResultDTO


def engine_definition_of(definition: DefinitionDTO) -> EngineDefinitionDTO:
    return EngineDefinitionDTO(
        kind=definition.kind,
        name=definition.name,
        content=definition.content,
        create_only=definition.create_only,
        pack=definition.pack,
    )


def definition_result_of(engine_result: EngineDefinitionResultDTO) -> DefinitionResultDTO:
    return DefinitionResultDTO(
        accepted=engine_result.accepted,
        outcome=engine_result.outcome,
        version=engine_result.version,
        message=engine_result.message,
        problems=tuple(engine_result.problems),
        names=tuple(engine_result.names),
        content=engine_result.content,
    )
