"""What the client adds to the request of a route before the runtime sees it: the correlation id that follows a request across the services."""
from typing import Optional

from shared_logging import current_context


def current_correlation_id() -> Optional[str]:
    """The id of the trace the request belongs to (the one the client sent, else the trace id), read from `shared_logging`; None when nothing traces the request."""
    context = current_context()
    if not context:
        return None
    return context.correlation_id or context.trace_id


def with_correlation_id(request):
    """The request with its correlation id filled in when the client sent none (the request is not changed; the request id and the timestamp are the defaults of the DTO)."""
    if request.correlation_id:
        return request
    found = current_correlation_id()
    if found:
        return request.model_copy(update={"correlation_id": found})
    return request
