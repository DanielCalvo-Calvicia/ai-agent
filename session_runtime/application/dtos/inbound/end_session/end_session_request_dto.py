from session_runtime.application.dtos.inbound.base.base_request_dto import BaseRequestDTO


# Used by: `SessionService`, `SessionInboundPort`, `SessionRoutes`; the tests also use it.
# Path: session_runtime/application/runtime/session/session_service.py, session_runtime/application/ports/inbound/session_port.py, client_connection/infrastructure/inbound/http/session_routes.py
# Used for: the body of `POST /session/end`: the id of the session to close.
class EndSessionRequestDTO(BaseRequestDTO):
    session_id: str
