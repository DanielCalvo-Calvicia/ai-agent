from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter


# Used by: `new_session_runtime_port()`; the tests also use it.
# Path: composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: The client's port to the session runtime, answered by the runtime's session door.
class SessionRuntimeAdapter(SessionRuntimePort):
    """The client's port to the session runtime, answered by the runtime's session door. It holds no logic."""

    _door: SessionLinkAdapter

    def __init__(self, door: SessionLinkAdapter) -> None:
        self._door = door

    def start_session(self, request: StartSessionRequestDTO) -> StartSessionResponseDTO:
        return self._door.start_session(request)

    def end_session(self, request: EndSessionRequestDTO) -> EndSessionResponseDTO:
        return self._door.end_session(request)

    def message_received(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        return self._door.message_received(request)

    def is_available(self) -> bool:
        return self._door.is_available()
