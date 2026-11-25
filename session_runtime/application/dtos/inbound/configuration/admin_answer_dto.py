from dataclasses import dataclass
from typing import Any, Optional, Tuple


@dataclass(frozen=True)
class AdminAnswerDTO:
    """The answer to a request of the admin door: whether it was done, a message, the error code when it was not (`INVALID_DEFINITION`, `DEFINITION_NOT_FOUND`, `UNKNOWN_KIND`,
    `RELOAD_REFUSED`), the version of the configuration after it, the problems that made a definition refuse, the names listed, the content read and, for a reload, its status."""
    success: bool
    message: str
    error_code: Optional[str] = None
    version: int = 0
    problems: Tuple[str, ...] = ()
    names: Tuple[str, ...] = ()
    content: Optional[Any] = None
    status: Optional[str] = None
