from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Union

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.step.value_objects.step_name import StepName

STEP_REF_KEYS = ("step", "pause_if", "retry_on_status", "tools")


# Used by: `StepBuilder`, `Flow`, `Profile`; the tests also use it.
# Path: session_runtime/application/selector/step_builder.py, engine/domain/base_objects/flow/flow.py, engine/domain/base_objects/profile/profile.py
# Used for: One entry of the `steps` of a flow file: which step runs at this place, and the rules of the place.
@dataclass(frozen=True)
class StepRef:
    """One entry of the `steps` of a flow file: which step runs at this place, and the rules of the place.

    `pause_if` names the condition after which the flow stops and asks the user; `retry_on_status` runs the step again while its `next_step` says
    `retry` or `error`; `tools` limits the tools the step may use here (the narrowest level wins).
    """
    step: StepName
    pause_if: Optional[PauseConditionName] = None
    retry_on_status: bool = False
    tools: Optional[ToolLimit] = None

    def __post_init__(self) -> None:
        if not isinstance(self.retry_on_status, bool):
            raise InvalidValue(f"retry_on_status must be true or false, not {self.retry_on_status!r}")

    @classmethod
    def from_entry(cls, entry: Union[str, Mapping[str, Any]]) -> "StepRef":
        """From an entry of `steps`: a text is a step with no rules, an object has `step` and, optionally, the rules."""
        if isinstance(entry, str):
            entry_object = {"step": entry}
        else:
            entry_object = entry
        if not isinstance(entry_object, Mapping):
            raise InvalidValue(f"a step of a flow is a name or an object, not {entry!r}")
        unknown = [key for key in entry_object if key not in STEP_REF_KEYS]
        if unknown:
            raise InvalidValue(f"a step of a flow has the key {unknown[0]!r}, which is not one of: {', '.join(STEP_REF_KEYS)}")
        pause_if = None
        if entry_object.get("pause_if") is not None:
            pause_if = PauseConditionName.of(entry_object["pause_if"])
        tools = None
        if entry_object.get("tools") is not None:
            tools = ToolLimit.from_value(entry_object["tools"])
        return cls(
            step=StepName(entry_object.get("step")),
            pause_if=pause_if,
            retry_on_status=entry_object.get("retry_on_status", False),
            tools=tools,
        )

    def to_entry(self) -> Dict[str, Any]:
        entry: Dict[str, Any] = {"step": self.step.value}
        if self.pause_if is not None:
            entry["pause_if"] = self.pause_if.value
        if self.retry_on_status:
            entry["retry_on_status"] = True
        if self.tools is not None:
            entry["tools"] = self.tools.to_dict()
        return entry
