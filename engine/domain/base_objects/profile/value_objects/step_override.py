from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.prompt.value_objects.prompt_ref import PromptRef

OVERRIDE_KEYS = ("models", "tools", "prompt_replace", "prompt_append")


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: What a profile changes about ONE step in every flow it runs (`overrides.<step>`): its models, the tools it may use, and its prompt.
@dataclass(frozen=True)
class StepOverride:
    """What a profile changes about ONE step in every flow it runs (`overrides.<step>`): its models, the tools it may use, and its prompt.

    The prompt is changed with a reference to a text (`prompt_replace` takes the place of the step's prompt, `prompt_append` goes after it); the
    text itself is read by the application. The answer schema is the step's and a profile cannot change it. That the step exists, has a prompt
    and belongs to the flow is a rule over the profile and the steps together (operations/assembly).
    """
    models: Optional[ModelChoice] = None
    tools: Optional[ToolLimit] = None
    prompt_replace: Optional[PromptRef] = None
    prompt_append: Optional[PromptRef] = None

    @property
    def changes_prompt(self) -> bool:
        return self.prompt_replace is not None or self.prompt_append is not None

    @classmethod
    def from_dict(cls, override_data: Mapping[str, Any]) -> "StepOverride":
        if not isinstance(override_data, Mapping):
            raise InvalidValue(f"an override must be an object with some of: {', '.join(OVERRIDE_KEYS)}")
        unknown = [key for key in override_data if key not in OVERRIDE_KEYS]
        if unknown:
            raise InvalidValue(f"an override has the key {unknown[0]!r}, which is not one of: {', '.join(OVERRIDE_KEYS)}")
        models = None
        if override_data.get("models") is not None:
            models = ModelChoice.from_value(override_data["models"])
        tools = None
        if override_data.get("tools") is not None:
            tools = ToolLimit.from_value(override_data["tools"])
        prompt_replace = None
        if override_data.get("prompt_replace") is not None:
            prompt_replace = PromptRef.from_dict(override_data["prompt_replace"])
        prompt_append = None
        if override_data.get("prompt_append") is not None:
            prompt_append = PromptRef.from_dict(override_data["prompt_append"])
        return cls(
            models=models,
            tools=tools,
            prompt_replace=prompt_replace,
            prompt_append=prompt_append,
        )

    def to_dict(self) -> Dict[str, Any]:
        override_data: Dict[str, Any] = {}
        if self.models is not None:
            override_data["models"] = self.models.to_value()
        if self.tools is not None:
            override_data["tools"] = self.tools.to_dict()
        if self.prompt_replace is not None:
            override_data["prompt_replace"] = self.prompt_replace.to_dict()
        if self.prompt_append is not None:
            override_data["prompt_append"] = self.prompt_append.to_dict()
        return override_data
