from dataclasses import dataclass
from typing import Any, Dict, Optional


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
