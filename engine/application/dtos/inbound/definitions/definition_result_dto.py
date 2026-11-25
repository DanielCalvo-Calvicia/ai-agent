from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class DefinitionResultDTO:
    """What asking to add, change, remove, read or list a definition came to: `outcome` is `written`, `removed`, `found`, `listed`, `refused` (it did not validate, nothing changed:
    `problems` say why), `not_found` or `unknown_kind`; `version` is the version of the configuration after it; `names` are the names listed and `content` the definition read (or none)."""
    accepted: bool
    outcome: str
    version: int
    message: str = ""
    problems: Tuple[str, ...] = ()
    names: Tuple[str, ...] = ()
    content: Optional[object] = None
