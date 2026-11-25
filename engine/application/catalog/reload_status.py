from enum import Enum


class ReloadStatus(str, Enum):
    """How a reload ended: `SWAPPED` (a new snapshot is current), `UNCHANGED` (the files gave the same agent: nothing swapped) or `REFUSED` (the files cannot be used: the old
    snapshot stays)."""
    SWAPPED = "swapped"
    UNCHANGED = "unchanged"
    REFUSED = "refused"
