from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from engine.application.dtos.inbound.model_call.model_call_tool_dto import ModelCallToolDTO


# Used by: `request_of()`, `ModelCallPort`, `ModelCallService`, `ModelCallAdapter`, `engine_call_of()`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/application/ports/inbound/model_call_port.py,
# engine/application/services/model/model_call_service.py, engine/infrastructure/inbound/session_runtime_link/routes/model_call_adapter.py,
# session_runtime/application/mappers/outbound/model/model_link_mappers.py
# Used for: ONE call to ONE named model, as plain data: the id of the model, the message and the system prompt, the intent the call serves, the name and schema
# of the format of the answer (none: plain text), the sampling and the tools the ...
@dataclass(frozen=True)
class ModelCallRequestDTO:
    """ONE call to ONE named model, as plain data: the id of the model, the message and the system prompt, the intent the call serves, the name and schema of the format of the
    answer (none: plain text), the sampling and the tools the model is told about. The retries and the fallback models are not here: they are the caller's."""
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
    tools: Tuple[ModelCallToolDTO, ...] = ()
