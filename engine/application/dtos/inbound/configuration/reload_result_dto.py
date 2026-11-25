from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ReloadResultDTO:
    """How a reload came out: `status` is `swapped`, `unchanged` or `refused`, `version` the one that is current after it, `reason` why it was refused (names of files, never their
    content) and the names that changed. `dropped_versions` are the versions dropped while a pause still referred to them."""
    status: str
    version: int
    reason: str = ""
    profiles_added: Tuple[str, ...] = ()
    profiles_removed: Tuple[str, ...] = ()
    profiles_changed: Tuple[str, ...] = ()
    dropped_versions: Tuple[int, ...] = ()
