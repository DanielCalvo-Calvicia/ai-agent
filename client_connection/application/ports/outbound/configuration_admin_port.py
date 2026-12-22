from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO


# Used by: `RestHandler`, `AdminRoutes`, `ConfigurationAdminRuntimeAdapter`, `http_app()`, `admin_port()`, `new_app()`, `new_admin_port()`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py, client_connection/infrastructure/inbound/rest/routes/admin_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/configuration_admin_adapter.py,
# composition_root/containers/client_connection/http_container.py, composition_root/containers/client_connection/session_runtime_link_container.py,
# composition_root/dependencies/client_connection/routes_dependencies.py, composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: What the client (the admin routes) asks of the session runtime to change what the agent is made of while it runs.
class ConfigurationAdminPort(ABC):
    """What the client (the admin routes) asks of the session runtime to change what the agent is made of while it runs."""

    @abstractmethod
    def upsert_definition(self, kind: str, name: str, content: object, create_only: bool = False, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def dependents_of(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def reload_configuration(self) -> AdminAnswerDTO:
        raise NotImplementedError
