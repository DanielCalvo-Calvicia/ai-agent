from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ReloadResultDTO:
    """How a reload of the configuration came out, as the runtime holds it: `swapped`, `unchanged` or `refused`, the version that is current after it, why it was refused and
    the profiles that were added, removed or changed."""
    status: str
    version: int
    reason: str = ""
    profiles_added: Tuple[str, ...] = ()
    profiles_removed: Tuple[str, ...] = ()
    profiles_changed: Tuple[str, ...] = ()
