from enum import Enum


# Used by: `ConfigurationReloader`, `DefinitionsService`, `ReloadOutcome`; the tests also use it.
# Path: engine/application/catalog/configuration_reloader.py, engine/application/catalog/definitions_service.py, engine/application/catalog/reload_outcome.py
# Used for: How a reload ended: `SWAPPED` (a new snapshot is current), `UNCHANGED` (the files gave the same agent: nothing swapped) or `REFUSED` (the files
# cannot be used: the old snapshot stays).
class ReloadStatus(str, Enum):
    """How a reload ended: `SWAPPED` (a new snapshot is current), `UNCHANGED` (the files gave the same agent: nothing swapped) or `REFUSED` (the files cannot be used: the old
    snapshot stays)."""
    SWAPPED = "swapped"
    UNCHANGED = "unchanged"
    REFUSED = "refused"
