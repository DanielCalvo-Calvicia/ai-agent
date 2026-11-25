from dataclasses import dataclass
from typing import Any, Optional, Tuple


@dataclass(frozen=True)
class DefinitionResultDTO:
    """What the engine answered to a request about a definition: whether it was accepted, how it came out (`written`, `removed`, `found`, `listed`, `refused`, `not_found` or
    `unknown_kind`), the version of the configuration after it, why it was refused, and the names listed or the content read."""
    accepted: bool
    outcome: str
    version: int
    message: str = ""
    problems: Tuple[str, ...] = ()
    names: Tuple[str, ...] = ()
    content: Optional[Any] = None
