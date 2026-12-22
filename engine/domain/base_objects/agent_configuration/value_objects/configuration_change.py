from dataclasses import dataclass
from typing import Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ReloadOutcome`, `reload_result_of()`, `configuration_change_between()`, `packed_change_between()`; the tests also use it.
# Path: engine/application/catalog/reload_outcome.py, engine/application/mappers/inbound/configuration/configuration_mappers.py,
# engine/domain/operations/assembly/configuration_changes.py
# Used for: What a new configuration changed against the one it replaces, by name: for the profiles, the flows, the steps, the model sets and the MCP servers,
# the ones added, removed and changed, and the steps whose prompt changed.
@dataclass(frozen=True)
class ConfigurationChange:
    """What a new configuration changed against the one it replaces, by name: for the profiles, the flows, the steps, the model sets and the MCP servers, the ones added, removed and changed, and the steps whose prompt changed. A name is in one list
    only. It says nothing of why: it is the difference of two assemblies."""
    profiles_added: Tuple[str, ...] = ()
    profiles_removed: Tuple[str, ...] = ()
    profiles_changed: Tuple[str, ...] = ()
    flows_added: Tuple[str, ...] = ()
    flows_removed: Tuple[str, ...] = ()
    flows_changed: Tuple[str, ...] = ()
    steps_added: Tuple[str, ...] = ()
    steps_removed: Tuple[str, ...] = ()
    steps_changed: Tuple[str, ...] = ()
    model_sets_added: Tuple[str, ...] = ()
    model_sets_removed: Tuple[str, ...] = ()
    model_sets_changed: Tuple[str, ...] = ()
    prompts_changed: Tuple[str, ...] = ()
    servers_added: Tuple[str, ...] = ()
    servers_removed: Tuple[str, ...] = ()
    servers_changed: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in self.__dataclass_fields__:
            names = getattr(self, field_name)
            if isinstance(names, str) or not hasattr(names, "__iter__"):
                raise InvalidValue(f"{field_name} must be a list of names.")
            kept = []
            for name in names:
                if not isinstance(name, str) or not name.strip():
                    raise InvalidValue(f"{field_name} must hold names that are not blank, not {name!r}.")
                kept.append(name)
            object.__setattr__(
                self,
                field_name,
                tuple(kept),
            )

    def is_empty(self) -> bool:
        """True when nothing was added, removed or changed."""
        for field_name in self.__dataclass_fields__:
            if getattr(self, field_name):
                return False
        return True
