from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO


# Used by: `client_link()`, `new_session_link()`, `SessionService`, `SessionLinkAdapter`; the tests also use it.
# Path: composition_root/containers/session_runtime/client_link_container.py, composition_root/dependencies/session_runtime/client_link_dependencies.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/infrastructure/inbound/client_link/routes/session_adapter.py
# Used for: What the HTTP layer calls: the three operations of a session and whether the service can attempt a message.
class SessionInboundPort(ABC):
    """What the HTTP layer calls: the three operations of a session and whether the service can attempt a message."""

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
        """True if the agent is configured well enough to attempt a message. No LLM call is made."""
        raise NotImplementedError
