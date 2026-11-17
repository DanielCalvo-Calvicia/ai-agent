from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from domain.base_objects.prompt.value_objects.prompt_ref import PromptRef

OVERRIDE_KEYS = ("models", "tools", "prompt_replace", "prompt_append")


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
    def from_dict(cls, data: Mapping[str, Any]) -> "StepOverride":
        if not isinstance(data, Mapping):
            raise InvalidValue(f"an override must be an object with some of: {', '.join(OVERRIDE_KEYS)}")
        unknown = [key for key in data if key not in OVERRIDE_KEYS]
        if unknown:
            raise InvalidValue(f"an override has the key {unknown[0]!r}, which is not one of: {', '.join(OVERRIDE_KEYS)}")
        return cls(
            models=ModelChoice.from_value(data["models"]) if data.get("models") is not None else None,
            tools=ToolLimit.from_value(data["tools"]) if data.get("tools") is not None else None,
            prompt_replace=PromptRef.from_dict(data["prompt_replace"]) if data.get("prompt_replace") is not None else None,
            prompt_append=PromptRef.from_dict(data["prompt_append"]) if data.get("prompt_append") is not None else None,
        )

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {}
        if self.models is not None:
            data["models"] = self.models.to_value()
        if self.tools is not None:
            data["tools"] = self.tools.to_dict()
        if self.prompt_replace is not None:
            data["prompt_replace"] = self.prompt_replace.to_dict()
        if self.prompt_append is not None:
            data["prompt_append"] = self.prompt_append.to_dict()
        return data
