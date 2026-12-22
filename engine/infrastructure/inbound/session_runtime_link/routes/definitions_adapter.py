from engine.infrastructure.inbound.session_runtime_link.helpers.require_type import require_type
from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO
from engine.application.ports.inbound.definitions_port import DefinitionsPort


# Used by: `new_definitions_adapter()`, `DefinitionsLinkAdapter`.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py, session_runtime/infrastructure/outbound/engine_link/definitions_adapter.py
# Used for: The door the runtime calls to add, change, remove, read and list the definitions of the agent.
class DefinitionsAdapter:
    """The door the runtime calls to add, change, remove, read and list the definitions of the agent. It checks that it was given a definition where one is needed and passes the
    call to the port; it holds no logic."""

    _port: DefinitionsPort

    def __init__(self, port: DefinitionsPort) -> None:
        self._port = port

    def upsert(self, definition: DefinitionDTO, pack: str = "") -> DefinitionResultDTO:
        require_type(
            definition,
            DefinitionDTO,
            "A definition is a DefinitionDTO.",
        )
        return self._port.upsert_definition(definition, pack)

    def remove(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return self._port.remove_definition(kind, name, pack)

    def read(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return self._port.read_definition(kind, name, pack)

    def names(self, kind: str, pack: str = "") -> DefinitionResultDTO:
        return self._port.list_definitions(kind, pack)

    def dependents(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return self._port.dependents_of(kind, name, pack)
