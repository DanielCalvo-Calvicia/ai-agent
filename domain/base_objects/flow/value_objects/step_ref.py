from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Union

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from domain.base_objects.step.value_objects.step_name import StepName

STEP_REF_KEYS = ("step", "pause_if", "retry_on_status", "tools")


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
        item = {"step": entry} if isinstance(entry, str) else entry
        if not isinstance(item, Mapping):
            raise InvalidValue(f"a step of a flow is a name or an object, not {entry!r}")
        unknown = [key for key in item if key not in STEP_REF_KEYS]
        if unknown:
            raise InvalidValue(f"a step of a flow has the key {unknown[0]!r}, which is not one of: {', '.join(STEP_REF_KEYS)}")
        return cls(
            step=StepName(item.get("step")),
            pause_if=PauseConditionName.of(item["pause_if"]) if item.get("pause_if") is not None else None,
            retry_on_status=item.get("retry_on_status", False),
            tools=ToolLimit.of(item["tools"]) if isinstance(item.get("tools"), Mapping) else None,
        )

    def to_entry(self) -> Dict[str, Any]:
        entry: Dict[str, Any] = {"step": self.step.value}
        if self.pause_if is not None:
            entry["pause_if"] = self.pause_if.value
        if self.retry_on_status:
            entry["retry_on_status"] = True
        if self.tools is not None:
            entry["tools"] = {"servers": sorted(self.tools.servers), "tools": sorted(self.tools.tools)}
        return entry
