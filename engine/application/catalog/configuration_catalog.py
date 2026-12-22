import threading
from typing import Dict, List, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot

MAX_OLDER_SNAPSHOTS = 3     # the snapshots kept besides the current one, each while a run or a pause refers to it (Q14-7)


# Used by: `new_catalog()`, `new_configuration_service()`, `ConfigurationReloader`, `ConfigurationService`, `DefinitionsService`, `PackCatalogView`,
# `PackedDefinitionsService`; the tests also use it.
# Path: composition_root/dependencies/engine/catalog_dependencies.py, engine/application/catalog/configuration_reloader.py,
# engine/application/catalog/configuration_service.py, engine/application/catalog/definitions_service.py, engine/application/catalog/pack_catalog_view.py,
# engine/application/catalog/packed_definitions_service.py
# Used for: Holds the current configuration snapshot behind a lock; `swap` is atomic.
class ConfigurationCatalog:
    """Holds the current configuration snapshot behind a lock; `swap` is atomic. A run (or a pause) that began with a snapshot `pin`s it and `unpin`s it when it ends: an older
    snapshot is kept while it is pinned, up to `MAX_OLDER_SNAPSHOTS` of them. A run in progress is never touched. Beyond the cap the oldest snapshot is dropped, and `swap` says
    which versions were dropped while still pinned, so whoever owns those pauses can discard them."""

    _lock: threading.RLock
    _current: ConfigurationSnapshot
    _older: Dict[int, ConfigurationSnapshot]
    _pins: Dict[int, int]

    def __init__(self, first: ConfigurationSnapshot) -> None:
        self._lock = threading.RLock()
        self._current = first
        self._older = {}
        self._pins = {}

    def current(self) -> ConfigurationSnapshot:
        with self._lock:
            return self._current

    def get(self, version: int) -> Optional[ConfigurationSnapshot]:
        """The snapshot of that version while it is still kept, else None."""
        with self._lock:
            if version == self._current.version:
                return self._current
            return self._older.get(version)

    def versions(self) -> Tuple[int, ...]:
        """The versions kept, the oldest first."""
        with self._lock:
            return tuple(sorted([self._current.version, *self._older]))

    def pins(self) -> Tuple[Tuple[int, int], ...]:
        """How many runs and pauses refer to each version that is referred to, as `(version, count)`, the oldest first."""
        with self._lock:
            return tuple(sorted(self._pins.items()))

    def swap(self, snapshot: ConfigurationSnapshot) -> Tuple[int, ...]:
        """Makes `snapshot` the current one, at once. Its version must be higher than the current. Returns the versions that were dropped while a run or a pause still referred
        to them (the oldest, beyond the cap)."""
        with self._lock:
            if snapshot.version <= self._current.version:
                raise InvalidValue(f"A new snapshot must have a higher version than {self._current.version}, not {snapshot.version}.")
            self._older[self._current.version] = self._current
            self._current = snapshot
            return self._forget_what_is_not_needed()

    def pin(self, version: Optional[int] = None) -> ConfigurationSnapshot:
        """A run or a pause starts to refer to a snapshot (the current one when no version is given). KeyError when that version is gone."""
        with self._lock:
            wanted = self._current.version if version is None else version
            snapshot = self.get(wanted)
            if snapshot is None:
                raise KeyError(wanted)
            self._pins[wanted] = self._pins.get(wanted, 0) + 1
            return snapshot

    def unpin(self, version: int) -> None:
        """A run or a pause stops referring to a snapshot; an older one nobody refers to is dropped."""
        with self._lock:
            held = self._pins.get(version, 0)
            if held <= 1:
                self._pins.pop(version, None)
            else:
                self._pins[version] = held - 1
            self._forget_what_is_not_needed()

    def _forget_what_is_not_needed(self) -> Tuple[int, ...]:
        """Drops the older snapshots nobody refers to, then the oldest ones beyond the cap. Returns the pinned versions dropped by the cap."""
        for version in list(self._older):
            if self._pins.get(version, 0) == 0:
                del self._older[version]
        dropped_while_pinned: List[int] = []
        while len(self._older) > MAX_OLDER_SNAPSHOTS:
            oldest = min(self._older)
            del self._older[oldest]
            self._pins.pop(oldest, None)
            dropped_while_pinned.append(oldest)
        return tuple(dropped_while_pinned)
