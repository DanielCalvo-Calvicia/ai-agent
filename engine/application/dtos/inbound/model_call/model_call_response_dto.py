from dataclasses import dataclass
from typing import Any, Dict, Optional


# Used by: `model_call_response_of()`, `ModelCallPort`, `ModelCallService`, `ModelCallAdapter`, `model_answer_of()`.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/application/ports/inbound/model_call_port.py,
# engine/application/services/model/model_call_service.py, engine/infrastructure/inbound/session_runtime_link/routes/model_call_adapter.py,
# session_runtime/application/mappers/outbound/model/model_link_mappers.py
# Used for: What one call gave back, with no meaning given to it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call.
@dataclass(frozen=True)
class ModelCallResponseDTO:
    """What one call gave back, with no meaning given to it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call."""
    text: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    model: str = ""
    provider: str = ""
    duration_ms: int = 0
    finish_reason: Optional[str] = None
