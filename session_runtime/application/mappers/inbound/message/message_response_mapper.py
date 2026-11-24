from typing import Any, Dict, Optional

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult


# Used by: `MessageService`; the tests also use it.
# Path: session_runtime/application/runtime/session/message_service.py
# Used for: The answer of /session/message from the result of a run.
def message_response_of(
    flow_result: FlowResult,
    request: MessageReceivedRequestDTO,
    pause_id: Optional[str],
    output: Optional[Dict[str, Any]],
    discarded: bool,
) -> MessageReceivedResponseDTO:
    """The answer of /session/message from the result of a run. It converts; the service decides. `pause_id` and `output` are None when they do not apply. It was
    `MessageResponseMapper.of`: it stores nothing, so it is a function."""
    return MessageReceivedResponseDTO(
        response=flow_result.reply,
        movements=list(flow_result.movements),
        gesture=flow_result.gesture,
        awaiting_user_input=flow_result.paused is not None,
        flow=flow_result.flow,
        success=True,
        profile=request.profile,
        output=output,
        pause_id=pause_id,
        discarded_pause=discarded,
    )
