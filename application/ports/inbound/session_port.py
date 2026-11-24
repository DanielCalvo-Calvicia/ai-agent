from abc import ABC, abstractmethod

from application.dtos.inbound.end_session_request_dto import EndSessionRequestDTO
from application.dtos.inbound.end_session_response_dto import EndSessionResponseDTO
from application.dtos.inbound.message_received_request_dto import MessageReceivedRequestDTO
from application.dtos.inbound.message_received_response_dto import MessageReceivedResponseDTO
from application.dtos.inbound.start_session_request_dto import StartSessionRequestDTO
from application.dtos.inbound.start_session_response_dto import StartSessionResponseDTO


# Used by: `SessionService`, `InboundAdapters`, `HealthRoutes`, `SessionRoutes`; the tests also use it.
# Path: application/engine/session/session_service.py, composition_root/inbound_adapters.py, infrastructure/inbound/http/health_routes.py,
# infrastructure/inbound/http/session_routes.py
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
