from application.dtos.inbound.base_request_dto import BaseRequestDTO


# Used by: `SessionService`, `SessionInboundPort`, `SessionRoutes`; the tests also use it.
# Path: application/engine/session/session_service.py, application/ports/inbound/session_port.py, infrastructure/inbound/http/session_routes.py
# Used for: the body of `POST /session/end`: the id of the session to close.
class EndSessionRequestDTO(BaseRequestDTO):
    session_id: str
