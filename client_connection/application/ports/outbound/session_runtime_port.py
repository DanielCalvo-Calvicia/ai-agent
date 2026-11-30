from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO


# Used by: `RestHandler`, `HealthRoutes`, `SessionRoutes`, `SessionRuntimeAdapter`, `http_app()`, `session_runtime_port()`, `new_app()`,
# `new_session_runtime_port()`; the tests also use it.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py, client_connection/infrastructure/inbound/rest/routes/health_routes.py,
# client_connection/infrastructure/inbound/rest/routes/session_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py, composition_root/containers/client_connection/http_container.py,
# composition_root/containers/client_connection/session_runtime_link_container.py, composition_root/dependencies/client_connection/routes_dependencies.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: What the client (HTTP) asks of the session runtime: the three operations of a session and whether the service can attempt a message.
class SessionRuntimePort(ABC):
    """What the client (HTTP) asks of the session runtime: the three operations of a session and whether the service can attempt a message. The requests and the answers are the
    inbound DTOs of the runtime, which are also the contract of the HTTP routes."""

    @abstractmethod
    def start_session(self, request: StartSessionRequestDTO) -> StartSessionResponseDTO:
        raise NotImplementedError

    @abstractmethod
    def end_session(self, request: EndSessionRequestDTO) -> EndSessionResponseDTO:
        raise NotImplementedError

    @abstractmethod
    def message_received(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True if the agent is configured well enough to attempt a message. No model is called."""
        raise NotImplementedError
