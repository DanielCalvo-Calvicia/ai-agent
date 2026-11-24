from typing import Optional

from shared_logging import current_context


# Used by: `SessionRoutes`; the tests also use it.
# Path: client_connection/infrastructure/inbound/http/session_routes.py
# Used for: The id that follows a request across the services: the one the client sent, else the one of the trace the request belongs to (read from
# `shared_logging` here, so the application never imports it).
class CorrelationId:
    """The id that follows a request across the services: the one the client sent, else the one of the trace the request belongs to (read from `shared_logging`
    here, so the application never imports it)."""

    @staticmethod
    def current() -> Optional[str]:
        context = current_context()
        if not context:
            return None
        return context.correlation_id or context.trace_id

    @staticmethod
    def of(request):
        """The request with its correlation id filled in when the client sent none (the request is not changed)."""
        if request.correlation_id:
            return request
        found = CorrelationId.current()
        if found:
            return request.model_copy(update={"correlation_id": found})
        return request
