from typing import Optional

from session_runtime.application.dtos.inbound.base.base_request_dto import BaseRequestDTO


# Used by: `SessionService`, `SessionInboundPort`, `SessionRoutes`; the tests also use it.
# Path: session_runtime/application/runtime/session/session_service.py, session_runtime/application/ports/inbound/session_port.py, client_connection/infrastructure/inbound/http/session_routes.py
# Used for: the body of `POST /session/start`: who starts the session.
class StartSessionRequestDTO(BaseRequestDTO):
    username: str
    email: Optional[str] = None
    # Name of the chat, like the title of a chat in an online LLM. Its messages are grouped under it in Langfuse.
    session_name: Optional[str] = None
