from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.step.value_objects.step_name import StepName

FLOW_OVERRIDE_KEYS = ("models", "tools", "steps")


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: What a profile changes about ONE flow (`flows.<flow>`): the models of the whole flow, the tools it may use, and the models of single steps of it
# (`steps.<step>.models`, the most specific level of all).
@dataclass(frozen=True)
class FlowOverride:
    """What a profile changes about ONE flow (`flows.<flow>`): the models of the whole flow, the tools it may use, and the models of single steps
    of it (`steps.<step>.models`, the most specific level of all).

    The steps are kept by name; that the flow and the steps exist is a rule over the profile and the flows together (operations/assembly).
    """
    models: Optional[ModelChoice] = None
    tools: Optional[ToolLimit] = None
    step_models: Mapping[str, ModelChoice] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for step in self.step_models:
            StepName(step)
        object.__setattr__(
            self,
            "step_models",
            dict(self.step_models),
        )

    @classmethod
    def from_dict(cls, override_data: Mapping[str, Any]) -> "FlowOverride":
        if not isinstance(override_data, Mapping):
            raise InvalidValue(f"a flow change must be an object with some of: {', '.join(FLOW_OVERRIDE_KEYS)}")
        unknown = [key for key in override_data if key not in FLOW_OVERRIDE_KEYS]
        if unknown:
            raise InvalidValue(f"a flow change has the key {unknown[0]!r}, which is not one of: {', '.join(FLOW_OVERRIDE_KEYS)}")
        steps = override_data.get("steps")
        if steps is not None and not isinstance(steps, Mapping):
            raise InvalidValue(f"steps of a flow change must be an object of step names, not {steps!r}")
        step_models: Dict[str, ModelChoice] = {}
        for step, entry in (steps or {}).items():
            if not isinstance(entry, Mapping) or set(entry) != {"models"}:
                raise InvalidValue(f"steps.{step} must be an object with only `models`")
            step_models[step] = ModelChoice.from_value(entry["models"])
        models = None
        if override_data.get("models") is not None:
            models = ModelChoice.from_value(override_data["models"])
        tools = None
        if override_data.get("tools") is not None:
            tools = ToolLimit.from_value(override_data["tools"])
        return cls(
            models=models,
            tools=tools,
            step_models=step_models,
        )

    def to_dict(self) -> Dict[str, Any]:
        override_data: Dict[str, Any] = {}
        if self.models is not None:
            override_data["models"] = self.models.to_value()
        if self.tools is not None:
            override_data["tools"] = self.tools.to_dict()
        if self.step_models:
            override_data["steps"] = {step: {"models": choice.to_value()} for step, choice in self.step_models.items()}
        return override_data
