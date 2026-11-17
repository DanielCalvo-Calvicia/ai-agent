from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Mapping, Optional, Tuple

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.step.value_objects.state_field import StateField

INPUT_KEYS = ("requires", "accepts")


def _fields(which: str, value: Any) -> Tuple[StateField, ...]:
    if value is None:
        return ()
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise InvalidValue(f"inputs.{which} must be a list of state fields, not {value!r}")
    fields = tuple(StateField(name) for name in value)
    names = [field.value for field in fields]
    if len(set(names)) != len(names):
        raise InvalidValue(f"inputs.{which} names a field twice: {names}")
    return fields


@dataclass(frozen=True)
class InputNeeds:
    """The fields of the state a client may hand to a profile in `inputs` (what an earlier profile already found, when the client chains them).

    `requires` must come with the request (a missing one is refused with MISSING_INPUT before any model is called); `accepts` may come; a field
    in neither list is refused with INVALID_INPUT. A profile with no `inputs` takes none. That each name is a field of `config/state_fields.json`
    is a rule over the profile and the state together (operations/assembly).
    """
    requires: Tuple[StateField, ...] = ()
    accepts: Tuple[StateField, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "requires", tuple(self.requires))
        object.__setattr__(self, "accepts", tuple(self.accepts))

    @property
    def required_names(self) -> Tuple[str, ...]:
        return tuple(field.value for field in self.requires)

    @property
    def accepted_names(self) -> Tuple[str, ...]:
        return tuple(field.value for field in self.accepts)

    @property
    def allowed_names(self) -> FrozenSet[str]:
        """Every field a request may carry: the required ones and the accepted ones."""
        return frozenset(self.required_names) | frozenset(self.accepted_names)

    @property
    def is_empty(self) -> bool:
        return not self.requires and not self.accepts

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "InputNeeds":
        """From the `inputs` object of a profile: `{"requires": [...], "accepts": [...]}`, each part optional. Nothing is no inputs."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise InvalidValue(f"inputs must be an object with `requires` and `accepts`, not {data!r}")
        unknown = [key for key in data if key not in INPUT_KEYS]
        if unknown:
            raise InvalidValue(f"inputs has the key {unknown[0]!r}, which is not one of: {', '.join(INPUT_KEYS)}")
        return cls(_fields("requires", data.get("requires")), _fields("accepts", data.get("accepts")))

    def to_dict(self) -> Dict[str, Any]:
        return {"requires": list(self.required_names), "accepts": list(self.accepted_names)}
