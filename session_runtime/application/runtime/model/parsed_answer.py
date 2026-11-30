from dataclasses import dataclass

from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.domain.base_objects.default_response.response import Response


# Used by: `FallbackCaller`, `RetryingCaller`.
# Path: session_runtime/application/runtime/model/fallback_caller.py, session_runtime/application/runtime/model/retrying_caller.py
# Used for: What one successful attempt gave: the default `Response` the runtime read and the generic response of the engine it was read from.
@dataclass(frozen=True)
class ParsedAnswer:
    """What one successful attempt gave: the default `Response` the runtime read and the generic response of the engine it was read from."""
    response: Response
    generic: ModelAnswerDTO
