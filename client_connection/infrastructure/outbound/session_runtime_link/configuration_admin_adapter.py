from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter


# Used by: `new_admin_port()`.
# Path: composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: The client's admin port, answered by the runtime's admin door.
class ConfigurationAdminRuntimeAdapter(ConfigurationAdminPort):
    """The client's admin port, answered by the runtime's admin door. It holds no logic."""

    _door: ConfigurationAdminLinkAdapter

    def __init__(self, door: ConfigurationAdminLinkAdapter) -> None:
        self._door = door

    def upsert_definition(self, kind: str, name: str, content: object, create_only: bool = False, pack: str = "") -> AdminAnswerDTO:
        return self._door.upsert_definition(kind, name, content, create_only, pack)

    def remove_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._door.remove_definition(kind, name, pack)

    def read_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._door.read_definition(kind, name, pack)

    def list_definitions(self, kind: str, pack: str = "") -> AdminAnswerDTO:
        return self._door.list_definitions(kind, pack)

    def dependents_of(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        return self._door.dependents_of(kind, name, pack)

    def reload_configuration(self) -> AdminAnswerDTO:
        return self._door.reload_configuration()
