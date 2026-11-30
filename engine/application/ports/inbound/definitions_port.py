from abc import ABC, abstractmethod

from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO


# Used by: `DefinitionsService`, `DefinitionsAdapter`.
# Path: engine/application/catalog/definitions_service.py, engine/infrastructure/inbound/session_runtime_link/routes/definitions_adapter.py
# Used for: What the engine offers to change what the agent is made of while it runs: add or replace a definition, remove one, read one and list a kind.
class DefinitionsPort(ABC):
    """What the engine offers to change what the agent is made of while it runs: add or replace a definition, remove one, read one and list a kind. A definition is checked with the
    same rules as the files at start BEFORE anything is written; one that does not validate changes nothing and the answer says why."""

    @abstractmethod
    def upsert_definition(self, definition: DefinitionDTO) -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str) -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str) -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str) -> DefinitionResultDTO:
        raise NotImplementedError
