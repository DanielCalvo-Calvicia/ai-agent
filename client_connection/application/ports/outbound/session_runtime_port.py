from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO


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
