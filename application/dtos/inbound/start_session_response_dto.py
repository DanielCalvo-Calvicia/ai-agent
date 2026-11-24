from application.dtos.inbound.base_response_dto import BaseResponseDTO


# Used by: `SessionService`, `SessionInboundPort`; the tests also use it.
# Path: application/engine/session/session_service.py, application/ports/inbound/session_port.py
# Used for: the answer of `POST /session/start`.
class StartSessionResponseDTO(BaseResponseDTO):
    session_id: str
