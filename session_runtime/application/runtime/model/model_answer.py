from dataclasses import dataclass
from typing import Optional

from engine.application.dtos.outbound.llm import GenericResponse, SelectedModel
from session_runtime.domain.base_objects.default_response.response import Response


# Used by: `ModelCaller`.
# Path: session_runtime/application/runtime/model/model_caller.py
# Used for: What a call to a model came to: the response, the model that really answered (the chosen one, or a fallback model) and when the call started and
# ended (wall clock, nanoseconds) and how long it took (retries, waits and fallback ...
@dataclass(frozen=True)
class ModelAnswer:
    """What a call to a model came to: the response, the model that really answered (the chosen one, or a fallback model) and when the call started and ended
    (wall clock, nanoseconds) and how long it took (retries, waits and fallback included). It is data: whoever asked decides what to record."""
    response: Response
    answered_by: SelectedModel
    started_ns: int
    ended_ns: int
    duration_ms: int
    generic: Optional[GenericResponse] = None
