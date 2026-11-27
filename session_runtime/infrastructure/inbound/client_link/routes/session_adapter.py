from session_runtime.infrastructure.inbound.client_link.helpers.require_type import require_type
from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO
from session_runtime.application.ports.inbound.session_port import SessionInboundPort


# Used by: `SessionRuntimeAdapter`, `session_runtime_port()`, `new_session_runtime_port()`, `new_session_link()`, `ClientLinkHandler`; the tests also use it.
# Path: client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py,
# composition_root/containers/client_connection/session_runtime_link_container.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, session_runtime/infrastructure/inbound/client_link/client_link_handler.py
# Used for: The door the client calls to start a session, end it, send it a message and know whether the service can attempt one.
class SessionLinkAdapter:
    """The door the client calls to start a session, end it, send it a message and know whether the service can attempt one. It checks that it was given the request of the
    operation it names and passes it to the port; it holds no logic."""

    _port: SessionInboundPort

    def __init__(self, port: SessionInboundPort) -> None:
        self._port = port

    def start_session(self, request: StartSessionRequestDTO) -> StartSessionResponseDTO:
        require_type(
            request,
            StartSessionRequestDTO,
            "Starting a session takes a StartSessionRequestDTO.",
        )
        return self._port.start_session(request)

    def end_session(self, request: EndSessionRequestDTO) -> EndSessionResponseDTO:
        require_type(
            request,
            EndSessionRequestDTO,
            "Ending a session takes an EndSessionRequestDTO.",
        )
        return self._port.end_session(request)

    def message_received(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        require_type(
            request,
            MessageReceivedRequestDTO,
            "A message takes a MessageReceivedRequestDTO.",
        )
        return self._port.message_received(request)

    def is_available(self) -> bool:
        return self._port.is_available()
