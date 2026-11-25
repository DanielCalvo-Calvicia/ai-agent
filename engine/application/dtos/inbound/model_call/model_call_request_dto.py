from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from engine.application.dtos.inbound.model_call.model_call_tool_dto import ModelCallToolDTO


@dataclass(frozen=True)
class ModelCallRequestDTO:
    """ONE call to ONE named model, as plain data: the id of the model, the message and the system prompt, the name and schema of the format of the answer (none: plain text), the
    sampling, the intent the call serves and the tools the model is told about. The retries and the fallback models are not here: they are the caller's."""
    model_id: str
    message: str
    system_prompt: Optional[str] = None
    intent_primary: str = "information_request"
    response_format_name: Optional[str] = None
    response_format_schema: Optional[Dict[str, Any]] = None
    temperature: float = 1.0
    max_tokens: int = 10000
    tools: Tuple[ModelCallToolDTO, ...] = ()
