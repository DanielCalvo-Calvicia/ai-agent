from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.profile.errors.inputs_error import INVALID_INPUT, MISSING_INPUT, InputsError
from engine.domain.base_objects.step.value_objects.state_field import StateField

INPUT_KEYS = ("requires", "accepts")
# What a model answer carries that is never an input: the token usage and the raw text are always dropped.
INTERNAL_INPUTS = ("tokens_usage", "raw", "text")
# The fields a client may send as a structured part of an earlier `Response` (read with the same checks as a model answer).
RESPONSE_INPUTS = (
    "intent",
    "user_goal",
    "mcp_routing",
    "task_category",
    "actions",
    "missing_information",
    "constraints",
    "safety_and_validation",
    "next_step",
)
# The fields that are plain values, and the type each must be (a number is not a bool).
PLAIN_INPUTS = {"reply": (str,), "speech_seconds": (int, float)}


def _fields(which: str, raw_fields: Any) -> Tuple[StateField, ...]:
    if raw_fields is None:
        return ()
    if isinstance(raw_fields, str) or not isinstance(raw_fields, (list, tuple)):
        raise InvalidValue(f"inputs.{which} must be a list of state fields, not {raw_fields!r}")
    fields = tuple(StateField(name) for name in raw_fields)
    names = [field.value for field in fields]
    if len(set(names)) != len(names):
        raise InvalidValue(f"inputs.{which} names a field twice: {names}")
    return fields


# Used by: `Profile`, `StateInputs`, `InputsReader`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py, session_runtime/application/selector/state_inputs.py,
# session_runtime/domain/operations/inputs/inputs_reader.py
# Used for: The fields of the state a client may hand to a profile in `inputs` (what an earlier profile already found, when the client chains them).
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
        object.__setattr__(
            self,
            "requires",
            tuple(self.requires),
        )
        object.__setattr__(
            self,
            "accepts",
            tuple(self.accepts),
        )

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
    def from_dict(cls, inputs_data: Optional[Mapping[str, Any]]) -> "InputNeeds":
        """From the `inputs` object of a profile: `{"requires": [...], "accepts": [...]}`, each part optional. Nothing is no inputs."""
        if inputs_data is None:
            return cls()
        if not isinstance(inputs_data, Mapping):
            raise InvalidValue(f"inputs must be an object with `requires` and `accepts`, not {inputs_data!r}")
        unknown = [key for key in inputs_data if key not in INPUT_KEYS]
        if unknown:
            raise InvalidValue(f"inputs has the key {unknown[0]!r}, which is not one of: {', '.join(INPUT_KEYS)}")
        return cls(
            _fields(
                "requires",
                inputs_data.get("requires"),
            ),
            _fields(
                "accepts",
                inputs_data.get("accepts"),
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {"requires": list(self.required_names), "accepts": list(self.accepted_names)}

    @staticmethod
    def is_structured(name: str) -> bool:
        """Whether the input is a structured part of a Response (`RESPONSE_INPUTS`), read with the checks of a model answer."""
        return name in RESPONSE_INPUTS

    def accepted(self, profile_name: str, inputs: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
        """The inputs of a request that this profile takes, without the internal ones. Raises InputsError: MISSING_INPUT when a required one is not
        there, INVALID_INPUT when one is in neither list.

        Inputs are DATA, never instructions: they fill state fields and are never added to a prompt as text of the client. Reading the structured ones
        (`RESPONSE_INPUTS`) as a `Response` and checking the plain ones with `check_plain` is done after this.
        """
        given = {}
        for name, input_value in (inputs or {}).items():
            if name not in INTERNAL_INPUTS:
                given[name] = input_value
        missing = [name for name in self.required_names if name not in given]
        if missing:
            raise InputsError(
                MISSING_INPUT,
                f"The profile {profile_name!r} needs the input {', '.join(missing)}.",
            )
        unknown = [name for name in given if name not in self.allowed_names]
        if unknown:
            raise InputsError(
                INVALID_INPUT,
                f"The profile {profile_name!r} does not take the input {', '.join(unknown)}.",
            )
        return given

    @staticmethod
    def check_plain(name: str, input_value: Any) -> None:
        """A plain input (not a part of a Response) must be a field the service knows and have the right type; `reply` is a text and `speech_seconds`
        a number. Any other catalog field passes `accepted` but is refused here, so a client cannot fill a field it has no business with."""
        expected = PLAIN_INPUTS.get(name)
        if expected is None or isinstance(
            input_value,
            bool,
        ) or not isinstance(
            input_value,
            expected,
        ):
            raise InputsError(INVALID_INPUT, f"The input {name!r} is not valid.")
