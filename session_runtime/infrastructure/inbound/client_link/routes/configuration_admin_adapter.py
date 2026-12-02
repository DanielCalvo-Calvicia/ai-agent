from session_runtime.infrastructure.inbound.client_link.helpers.require_type import require_type
from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort


# Used by: `ConfigurationAdminRuntimeAdapter`, `admin_port()`, `new_admin_port()`, `new_admin_link()`, `ClientLinkHandler`.
# Path: client_connection/infrastructure/outbound/session_runtime_link/configuration_admin_adapter.py,
# composition_root/containers/client_connection/session_runtime_link_container.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, session_runtime/infrastructure/inbound/client_link/client_link_handler.py
# Used for: The door the client calls to change the definitions of the agent while it runs.
class ConfigurationAdminLinkAdapter:
    """The door the client calls to change the definitions of the agent while it runs. It checks that the kind and the name are texts and passes the call to the port; it holds
    no logic."""

    _port: ConfigurationAdminPort

    def __init__(self, port: ConfigurationAdminPort) -> None:
        self._port = port

    def upsert_definition(self, kind: str, name: str, content: object, create_only: bool = False) -> AdminAnswerDTO:
        self._check(kind, name)
        require_type(create_only, bool, "create_only is true or false.")
        return self._port.upsert_definition(kind, name, content, create_only)

    def remove_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.remove_definition(kind, name)

    def read_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.read_definition(kind, name)

    def list_definitions(self, kind: str) -> AdminAnswerDTO:
        self._check(kind, "-")
        return self._port.list_definitions(kind)

    def dependents_of(self, kind: str, name: str) -> AdminAnswerDTO:
        self._check(kind, name)
        return self._port.dependents_of(kind, name)

    def reload_configuration(self) -> AdminAnswerDTO:
        return self._port.reload_configuration()

    @staticmethod
    def _check(kind: str, name: str) -> None:
        require_type(kind, str, "The kind and the name of a definition are texts.")
        require_type(name, str, "The kind and the name of a definition are texts.")
