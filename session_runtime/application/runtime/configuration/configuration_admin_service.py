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
}


class ConfigurationAdminService(ConfigurationAdminPort):
    """The admin door of the runtime: it forwards each request to the engine (the definitions and the reload) and gives the answer with the error code the HTTP contract names. It
    decides nothing: whether a definition validates is the engine's, and the next message is served by whatever snapshot the engine holds when it starts."""

    _definitions: DefinitionsPort
    _configuration: ConfigurationPort

    def __init__(self, definitions: DefinitionsPort, configuration: ConfigurationPort) -> None:
        self._definitions = definitions
        self._configuration = configuration

    def upsert_definition(self, kind: str, name: str, content: object) -> AdminAnswerDTO:
        return self._answer(
            self._definitions.upsert(
                DefinitionDTO(
                    kind,
                    name,
                    content,
                ),
            ),
        )

    def remove_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        return self._answer(self._definitions.remove(kind, name))

    def read_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        return self._answer(self._definitions.read(kind, name))

    def list_definitions(self, kind: str) -> AdminAnswerDTO:
        return self._answer(self._definitions.names(kind))

    def reload_configuration(self) -> AdminAnswerDTO:
        result = self._configuration.reload()
        refused = result.status == "refused"
        message = f"The configuration was reloaded ({result.status})."
        error_code = None
        if refused:
            message = f"The configuration was not reloaded: {result.reason}"
            error_code = "RELOAD_REFUSED"
        return AdminAnswerDTO(
            success=not refused,
            message=message,
            error_code=error_code,
            version=result.version,
            status=result.status,
        )

    @staticmethod
    def _answer(result: DefinitionResultDTO) -> AdminAnswerDTO:
        message = result.message or f"The definition was {result.outcome}."
        return AdminAnswerDTO(
            success=result.accepted,
            message=message,
            error_code=None if result.accepted else _ERROR_CODES.get(
                result.outcome,
                "INVALID_DEFINITION",
            ),
            version=result.version,
            problems=tuple(result.problems),
            names=tuple(result.names),
            content=result.content,
        )
