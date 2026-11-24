from typing import Optional

from application.dtos.inbound.message_received_response_dto import MessageReceivedResponseDTO
from application.engine.messages.messages import REFUSALS


# Used by: `refused_answer()`, `MessageService`; the tests also use it.
# Path: application/engine/messages/helpers/failure_answers.py, application/engine/session/message_service.py
# Used for: The answer of /session/message when a message could not be processed or was refused.
def failed_answer(reason: str, apology: str, error_code: Optional[str] = None) -> MessageReceivedResponseDTO:
    """The answer of /session/message when a message could not be processed or was refused. `response` is an apology that says what happened and why, so it can be spoken;
    `message` is the technical reason; `error_code` says which. It was `FailureAnswers.failed`: nothing needs to be stored, so it is a function."""
    return MessageReceivedResponseDTO(
        response=apology,
        message=reason,
        success=False,
        error_code=error_code,
    )


# Used by: `MessageService`; the tests also use it.
# Path: application/engine/session/message_service.py
# Used for: The answer for a refusal: one of the codes of `messages.py` with its own sentences.
def refused_answer(code: str) -> MessageReceivedResponseDTO:
    """The answer for a refusal: one of the codes of `messages.py` with its own sentences. It was `FailureAnswers.refused`."""
    reason, apology = REFUSALS[code]
    return failed_answer(reason, apology, code)
