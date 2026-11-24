from application.dtos.inbound.base_response_dto import BaseResponseDTO


# Used by: `SessionService`, `SessionInboundPort`.
# Path: application/engine/session/session_service.py, application/ports/inbound/session_port.py
# Used for: the answer of `POST /session/end`.
class EndSessionResponseDTO(BaseResponseDTO):
    success: bool
