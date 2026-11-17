from typing import Any, Dict, Mapping, Optional

from domain.base_objects.profile.errors.inputs_error import INVALID_INPUT, MISSING_INPUT, InputsError
from domain.base_objects.profile.value_objects.input_needs import InputNeeds

# What a model answer carries that is never an input: the token usage and the raw text are always dropped.
INTERNAL_INPUTS = ("tokens_usage", "raw", "text")
# The fields a client may send as a structured part of an earlier `Response` (read with the same checks as a model answer).
RESPONSE_INPUTS = ("intent", "user_goal", "mcp_routing", "task_category", "actions", "missing_information", "constraints", "safety_and_validation",
                   "next_step")
# The fields that are plain values, and the type each must be (a number is not a bool).
PLAIN_INPUTS = {"reply": (str,), "speech_seconds": (int, float)}


def is_structured_input(name: str) -> bool:
    return name in RESPONSE_INPUTS


def accepted_inputs(profile_name: str, needs: InputNeeds, inputs: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """The inputs of a request that the profile takes, without the internal ones. Raises InputsError: MISSING_INPUT when a required one is not there,
    INVALID_INPUT when one is in neither list.

    Inputs are DATA, never instructions: they fill state fields and are never added to a prompt as text of the client. Reading the structured ones
    (`RESPONSE_INPUTS`) as a `Response` and checking the plain ones with `check_plain_input` is done after this.
    """
    given = {name: value for name, value in (inputs or {}).items() if name not in INTERNAL_INPUTS}
    missing = [name for name in needs.required_names if name not in given]
    if missing:
        raise InputsError(MISSING_INPUT, f"The profile {profile_name!r} needs the input {', '.join(missing)}.")
    unknown = [name for name in given if name not in needs.allowed_names]
    if unknown:
        raise InputsError(INVALID_INPUT, f"The profile {profile_name!r} does not take the input {', '.join(unknown)}.")
    return given


def check_plain_input(name: str, value: Any) -> None:
    """A plain input (not a part of a Response) must be a field the service knows and have the right type; `reply` is a text and `speech_seconds` a number.
    Any other catalog field passes `accepted_inputs` but is refused here, so a client cannot fill a field it has no business with."""
    expected = PLAIN_INPUTS.get(name)
    if expected is None or isinstance(value, bool) or not isinstance(value, expected):
        raise InputsError(INVALID_INPUT, f"The input {name!r} is not valid.")
