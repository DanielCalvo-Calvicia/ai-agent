from dataclasses import dataclass
from typing import Dict, Union

from domain.base_objects.llm.request.reasoning.value_objects.reasoning_effort import ReasoningEffort


@dataclass(frozen=True)
class ReasoningConfig:
    """How much a model that can think is asked to think. Only the effort today."""
    effort: ReasoningEffort

    @classmethod
    def of(cls, effort: Union[ReasoningEffort, str]) -> "ReasoningConfig":
        return cls(ReasoningEffort.of(effort))

    def to_dict(self) -> Dict[str, str]:
        return {"effort": self.effort.value}
