from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort


class ConfigurationAdminLinkAdapter:
    """The door the client calls to change the definitions of the agent while it runs. It checks that the kind and the name are texts and passes the call to the port; it holds
    no logic."""

    _port: ConfigurationAdminPort

    def __init__(self, port: ConfigurationAdminPort) -> None:
        self._port = port

    def upsert_definition(self, kind: str, name: str, content: object) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.upsert_definition(kind, name, content)

    def remove_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.remove_definition(kind, name)

    def read_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.read_definition(kind, name)

    def list_definitions(self, kind: str) -> AdminAnswerDTO:
        self._check(kind, "-")
        return self._port.list_definitions(kind)

    def reload_configuration(self) -> AdminAnswerDTO:
        return self._port.reload_configuration()

    @staticmethod
    def _check(kind: str, name: str) -> None:
        if not isinstance(kind, str) or not isinstance(name, str):
            raise TypeError("The kind and the name of a definition are texts.")
