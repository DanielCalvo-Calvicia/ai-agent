from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO
from session_runtime.application.ports.inbound.session_port import SessionInboundPort


class SessionLinkAdapter:
    """The door the client calls to start a session, end it, send it a message and know whether the service can attempt one. It checks that it was given the request of the
    operation it names and passes it to the port; it holds no logic."""

    _port: SessionInboundPort

    def __init__(self, port: SessionInboundPort) -> None:
        self._port = port

    def start_session(self, request: StartSessionRequestDTO) -> StartSessionResponseDTO:
        if not isinstance(request, StartSessionRequestDTO):
            raise TypeError("Starting a session takes a StartSessionRequestDTO.")
        return self._port.start_session(request)

    def end_session(self, request: EndSessionRequestDTO) -> EndSessionResponseDTO:
        if not isinstance(request, EndSessionRequestDTO):
            raise TypeError("Ending a session takes an EndSessionRequestDTO.")
        return self._port.end_session(request)

    def message_received(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        if not isinstance(request, MessageReceivedRequestDTO):
            raise TypeError("A message takes a MessageReceivedRequestDTO.")
        return self._port.message_received(request)

    def is_available(self) -> bool:
        return self._port.is_available()
