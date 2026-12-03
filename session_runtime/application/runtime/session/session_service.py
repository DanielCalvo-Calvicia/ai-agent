from typing import Optional

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO
from session_runtime.application.runtime.messages.messages import INVALID_REQUEST, REFUSALS
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.ports.outbound.ids_port import IdsPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.session.session import Session
from engine.domain.operations.failure.classify_failure import classify_failure


# Used by: `session_service()`, `new_session_service()`; the tests also use it.
# Path: composition_root/containers/session_runtime/services_container.py, composition_root/dependencies/session_runtime/session_dependencies.py
# Used for: What the HTTP layer calls: start and end a session, send a message, and whether the service can attempt one.
class SessionService(SessionInboundPort):
    """What the HTTP layer calls: start and end a session, send a message, and whether the service can attempt one. Starts and ends sessions itself and hands each message to
    the `MessageService`. A session is made from the plain values of the request, so the domain decides what a valid username or email is: a request it refuses is
    `INVALID_REQUEST` (Q13-3 A), not a failure of the service."""

    _model: ModelPort
    _registry: SessionRegistry
    _messages: MessageService
    _ids: IdsPort
    _activity: Optional[ActivityPort]

    def __init__(self, model: ModelPort, registry: SessionRegistry, messages: MessageService, ids: IdsPort, activity: Optional[ActivityPort] = None) -> None:
        self._model = model
        self._registry = registry
        self._messages = messages
        self._ids = ids
        self._activity = activity

    def start_session(self, request: StartSessionRequestDTO) -> StartSessionResponseDTO:
        try:
            session_id = self._ids.new_session_id()
            self._registry.add(Session.start(
                session_id,
                request.username,
                request.email,
                request.session_name,
            ))
            if self._activity is not None:
                self._activity.session_started(session_id)
            return StartSessionResponseDTO(
                session_id=session_id,
                message="Session started successfully.",
                success=True,
            )
        except InvalidValue:
            return StartSessionResponseDTO(
                session_id="",
                message=REFUSALS[INVALID_REQUEST][0],
                success=False,
                error_code=INVALID_REQUEST,
            )
        except Exception as error:
            return StartSessionResponseDTO(
                session_id="",
                message=f"Failed to start session: {error}",
                success=False,
                error_code=classify_failure(error).value.upper(),
            )

    def end_session(self, request: EndSessionRequestDTO) -> EndSessionResponseDTO:
        ending = self._registry.get(request.session_id)
        if ending is not None:
            self._messages.release_session(ending)
        if self._activity is not None:
            self._activity.session_ended(request.session_id)
        if not self._registry.remove(request.session_id):
            return EndSessionResponseDTO(
                success=False,
                message="Session ID not found.",
                error_code="SESSION_NOT_FOUND",
            )
        return EndSessionResponseDTO(success=True, message="Session ended successfully.")

    def message_received(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        return self._messages.handle(request)

    def is_available(self) -> bool:
        return self._model.is_available()
