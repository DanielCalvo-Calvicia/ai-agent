from dataclasses import dataclass
from typing import Any, Dict, Optional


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
