from abc import ABC, abstractmethod

from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO


# Used by: `DefinitionsService`, `PackedDefinitionsService`, `DefinitionsAdapter`.
# Path: engine/application/catalog/definitions_service.py, engine/application/catalog/packed_definitions_service.py,
# engine/infrastructure/inbound/session_runtime_link/routes/definitions_adapter.py
# Used for: What the engine offers to change what the agent is made of while it runs: add or replace a definition, remove one, read one and list a kind.
class DefinitionsPort(ABC):
    """What the engine offers to change what the agent is made of while it runs: add or replace a definition, remove one, read one and list a kind. A definition is checked with the
    same rules as the files at start BEFORE anything is written; one that does not validate changes nothing and the answer says why. When the agent is made of packs (ADR-025) a
    definition belongs to a pack (`pack`; the price list to none): `pack_not_found` for a pack that does not exist, `pack_read_only` for a write to one that cannot be written."""

    @abstractmethod
    def upsert_definition(self, definition: DefinitionDTO, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def dependents_of(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        """The definitions that use this one, as `<kind>/<name>` in `names` (a prompt to its steps, a step to the flows and the profiles with their own steps that list it, a flow to the
        profiles that run it, a model set or an MCP server to the profiles and flows that name it); `not_found` when there is no such definition."""
        raise NotImplementedError
