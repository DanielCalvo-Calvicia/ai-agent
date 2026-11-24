from session_runtime.application.dtos.inbound.base.base_response_dto import BaseResponseDTO


# Used by: `SessionService`, `SessionInboundPort`; the tests also use it.
# Path: session_runtime/application/runtime/session/session_service.py, session_runtime/application/ports/inbound/session_port.py
# Used for: the answer of `POST /session/start`.
class StartSessionResponseDTO(BaseResponseDTO):
    session_id: str
