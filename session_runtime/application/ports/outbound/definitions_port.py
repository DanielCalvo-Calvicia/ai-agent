from abc import ABC, abstractmethod

from session_runtime.application.dtos.outbound.definitions.definition_dto import DefinitionDTO
from session_runtime.application.dtos.outbound.definitions.definition_result_dto import DefinitionResultDTO


# Used by: `ConfigurationAdminService`, `DefinitionsLinkAdapter`; the tests also use it.
# Path: session_runtime/application/runtime/configuration/configuration_admin_service.py,
# session_runtime/infrastructure/outbound/engine_link/definitions_adapter.py
# Used for: What the runtime asks of the engine to change what the agent is made of while it runs: add or replace a definition, remove one, read one, list a
# kind.
class DefinitionsPort(ABC):
    """What the runtime asks of the engine to change what the agent is made of while it runs: add or replace a definition, remove one, read one, list a kind. The engine checks a
    definition with the same rules as at start before anything is written; one that does not validate changes nothing."""

    @abstractmethod
    def upsert(self, definition: DefinitionDTO) -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def remove(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def read(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def names(self, kind: str, pack: str = "") -> DefinitionResultDTO:
        raise NotImplementedError

    @abstractmethod
    def dependents(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        """The definitions that use this one, as `<kind>/<name>` in `names`."""
        raise NotImplementedError
