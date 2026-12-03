from typing import Any, Dict, Optional, Sequence

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.token_count import TokenCount


# Used by: `MessageService`; the tests also use it.
# Path: session_runtime/application/runtime/session/message_service.py
# Used for: The data of `message_accepted`: what runs (the profile, the flow and the ORDERED steps of the flow, so a page can show the steps not reached yet),
# on which configuration snapshot, whether this message answers a question that was ...
def accepted_event_data(request: MessageReceivedRequestDTO, profile_name: str, flow_name: str, step_names: Sequence[str], snapshot_version: int, profile_hash: str,
                        resumed: bool) -> Dict[str, Any]:
    """The data of `message_accepted`: what runs (the profile, the flow and the ORDERED steps of the flow, so a page can show the steps not reached yet), on which configuration
    snapshot, whether this message answers a question that was waiting, and the request as the client sent it **without its token**."""
    return {
        "profile": profile_name,
        "flow": flow_name,
        "steps": list(step_names),
        "snapshot_version": snapshot_version,
        "profile_hash": profile_hash,
        "resumed": resumed,
        "request": request.model_dump(
            mode="json",
            by_alias=True,
            exclude={"token"},
        ),
    }


# Used by: `MessageService`.
# Path: session_runtime/application/runtime/session/message_service.py
# Used for: The data of `response_built`: the answer of the message as the client receives it (the envelope is the HTTP layer's).
def response_event_data(response: MessageReceivedResponseDTO) -> Dict[str, Any]:
    """The data of `response_built`: the answer of the message as the client receives it (the envelope is the HTTP layer's)."""
    return response.model_dump(mode="json")


# Used by: `MessageService`.
# Path: session_runtime/application/runtime/session/message_service.py
# Used for: The data of `message_ended`: the time of the whole message and its tokens and cost, which are the sums of the records of `MessageMetrics` (the same
# numbers the events of the model calls carry); the caller reads them from the ...
def ended_event_data(totals: TokenCount, message_cost: Optional[CostUsd], duration_ms: int) -> Dict[str, Any]:
    """The data of `message_ended`: the time of the whole message and its tokens and cost, which are the sums of the records of `MessageMetrics` (the same numbers the events of the
    model calls carry); the caller reads them from the metrics."""
    cost: Optional[float] = None
    if message_cost is not None:
        cost = float(message_cost)
    return {
        "duration_ms": duration_ms,
        "prompt_tokens": totals.prompt,
        "completion_tokens": totals.completion,
        "total_tokens": totals.total,
        "model_calls": totals.requests,
        "cost_usd": cost,
    }
