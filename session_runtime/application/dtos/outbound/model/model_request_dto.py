from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from session_runtime.application.dtos.outbound.model.model_tool_dto import ModelToolDTO


# Used by: `engine_call_of()`, `model_request_of()`, `ModelPort`, `ModelLinkAdapter`.
# Path: session_runtime/application/mappers/outbound/model/model_link_mappers.py, session_runtime/application/mappers/outbound/model/model_request_mapper.py,
# session_runtime/application/ports/outbound/model_port.py, session_runtime/infrastructure/outbound/engine_link/model_adapter.py
# Used for: ONE call to ONE named model, as the runtime sends it: the id of the model, the message and the system prompt, the intent the call serves, the name
# and schema of the format of the answer (none: plain text), the sampling and the ...
@dataclass(frozen=True)
class ModelRequestDTO:
    """ONE call to ONE named model, as the runtime sends it: the id of the model, the message and the system prompt, the intent the call serves, the name and schema of the format
    of the answer (none: plain text), the sampling and the tools the model is told about. Which model asks next, and whether to try again, are the runtime's decisions."""
    model_id: str
    message: str
    system_prompt: Optional[str] = None
    intent_primary: str = "information_request"
    intent_secondary: Tuple[str, ...] = ()
    intent_confidence: float = 0.0
    response_format_name: Optional[str] = None
    response_format_schema: Optional[Dict[str, Any]] = None
    temperature: float = 1.0
    top_p: Optional[float] = None
    seed: Optional[int] = None
    max_tokens: int = 10000
    reasoning_effort: Optional[str] = None
    tools: Tuple[ModelToolDTO, ...] = ()
