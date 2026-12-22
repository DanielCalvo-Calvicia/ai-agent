from engine.infrastructure.inbound.session_runtime_link.routes.definitions_adapter import DefinitionsAdapter
from session_runtime.application.dtos.outbound.definitions.definition_dto import DefinitionDTO
from session_runtime.application.dtos.outbound.definitions.definition_result_dto import DefinitionResultDTO
from session_runtime.application.mappers.outbound.definitions.definition_mappers import definition_result_of, engine_definition_of
from session_runtime.application.ports.outbound.definitions_port import DefinitionsPort


# Used by: `definitions_link()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's definitions port, answered by the engine's definitions door: it maps the call and the answer and holds no other logic.
class DefinitionsLinkAdapter(DefinitionsPort):
    """The runtime's definitions port, answered by the engine's definitions door: it maps the call and the answer and holds no other logic."""

    _door: DefinitionsAdapter

    def __init__(self, door: DefinitionsAdapter) -> None:
        self._door = door

    def upsert(self, definition: DefinitionDTO) -> DefinitionResultDTO:
        return definition_result_of(self._door.upsert(engine_definition_of(definition)))

    def remove(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return definition_result_of(self._door.remove(kind, name, pack))

    def read(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return definition_result_of(self._door.read(kind, name, pack))

    def names(self, kind: str, pack: str = "") -> DefinitionResultDTO:
        return definition_result_of(self._door.names(kind, pack))

    def dependents(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        return definition_result_of(self._door.dependents(kind, name, pack))
