from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO
from session_runtime.application.dtos.outbound.definitions.definition_dto import DefinitionDTO
from session_runtime.application.dtos.outbound.definitions.definition_result_dto import DefinitionResultDTO
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from session_runtime.application.ports.outbound.definitions_port import DefinitionsPort

_ERROR_CODES = {
    "refused": "INVALID_DEFINITION",
    "not_found": "DEFINITION_NOT_FOUND",
    "unknown_kind": "UNKNOWN_KIND",
    "exists": "DEFINITION_EXISTS",
    "pack_not_found": "PACK_NOT_FOUND",
    "pack_read_only": "PACK_READ_ONLY",
}


# Used by: `configuration_admin()`; the tests also use it.
# Path: composition_root/containers/session_runtime/admin_container.py
# Used for: The admin door of the runtime: it forwards each request to the engine (the definitions and the reload) and gives the answer with the error code the
# HTTP contract names.
class ConfigurationAdminService(ConfigurationAdminPort):
    """The admin door of the runtime: it forwards each request to the engine (the definitions and the reload) and gives the answer with the error code the HTTP contract names. It
    decides nothing: whether a definition validates is the engine's, and the next message is served by whatever snapshot the engine holds when it starts."""

    _definitions: DefinitionsPort
    _configuration: ConfigurationPort

    def __init__(self, definitions: DefinitionsPort, configuration: ConfigurationPort) -> None:
        self._definitions = definitions
        self._configuration = configuration

    def upsert_definition(self, kind: str, name: str, content: object, create_only: bool = False, pack: str = "") -> AdminAnswerDTO:
        return self._answer(
            self._definitions.upsert(
                DefinitionDTO(
                    kind,
                    name,
                    content,
                    create_only,
                    pack,
                ),
            ),
        )

    def remove_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._answer(self._definitions.remove(kind, name, pack))

    def read_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._answer(self._definitions.read(kind, name, pack))

    def list_definitions(self, kind: str, pack: str = "") -> AdminAnswerDTO:
        return self._answer(self._definitions.names(kind, pack))

    def dependents_of(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._answer(self._definitions.dependents(kind, name, pack))

    def reload_configuration(self) -> AdminAnswerDTO:
        reloaded = self._configuration.reload()
        refused = reloaded.status == "refused"
        message = f"The configuration was reloaded ({reloaded.status})."
        error_code = None
        if refused:
            message = f"The configuration was not reloaded: {reloaded.reason}"
            error_code = "RELOAD_REFUSED"
        return AdminAnswerDTO(
            success=not refused,
            message=message,
            error_code=error_code,
            version=reloaded.version,
            status=reloaded.status,
        )

    @staticmethod
    def _answer(definition_result: DefinitionResultDTO) -> AdminAnswerDTO:
        message = definition_result.message or f"The definition was {definition_result.outcome}."
        error_code = None
        if not definition_result.accepted:
            error_code = _ERROR_CODES.get(
                definition_result.outcome,
                "INVALID_DEFINITION",
            )
        return AdminAnswerDTO(
            success=definition_result.accepted,
            message=message,
            error_code=error_code,
            version=definition_result.version,
            problems=tuple(definition_result.problems),
            names=tuple(definition_result.names),
            content=definition_result.content,
        )
