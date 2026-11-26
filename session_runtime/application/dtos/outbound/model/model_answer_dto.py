from dataclasses import dataclass
from typing import Any, Dict, Optional


# Used by: `default_response_of()`, `model_answer_of()`, `ModelPort`, `FallbackCaller`, `ModelAnswer`, `ParsedAnswer`, `RetryingCaller`, `ModelLinkAdapter`; the
# tests also use it.
# Path: session_runtime/application/mappers/outbound/model/default_response_mapper.py, session_runtime/application/mappers/outbound/model/model_link_mappers.py,
# session_runtime/application/ports/outbound/model_port.py, session_runtime/application/runtime/model/fallback_caller.py,
# session_runtime/application/runtime/model/model_answer.py, session_runtime/application/runtime/model/parsed_answer.py,
# session_runtime/application/runtime/model/retrying_caller.py, session_runtime/infrastructure/outbound/engine_link/model_adapter.py
# Used for: What one call gave back, as the runtime receives it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call.
@dataclass(frozen=True)
class ModelAnswerDTO:
    """What one call gave back, as the runtime receives it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call. It has no meaning yet: the runtime
    reads it into its default response. The user's words may be in it: it is never logged."""
    text: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    model: str = ""
    provider: str = ""
    duration_ms: int = 0
    finish_reason: Optional[str] = None
