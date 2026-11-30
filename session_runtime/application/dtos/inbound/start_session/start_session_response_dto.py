from session_runtime.application.dtos.inbound.base.base_response_dto import BaseResponseDTO


# Used by: `SessionRuntimePort`, `start_session_answer()`, `SessionRuntimeAdapter`, `SessionInboundPort`, `SessionService`, `SessionLinkAdapter`; the tests also
# use it.
# Path: client_connection/application/ports/outbound/session_runtime_port.py, client_connection/infrastructure/inbound/rest/response/session_answers.py,
# client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py, session_runtime/application/ports/inbound/session_port.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/infrastructure/inbound/client_link/routes/session_adapter.py
# Used for: the answer of `POST /session/start`.
class StartSessionResponseDTO(BaseResponseDTO):
    session_id: str
