from dataclasses import dataclass
from typing import Dict, Union

from engine.domain.base_objects.llm.request.reasoning.value_objects.reasoning_effort import ReasoningEffort


# Used by: `request_of()`, `Request`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py
# Used for: How much a model that can think is asked to think.
@dataclass(frozen=True)
class ReasoningConfig:
    """How much a model that can think is asked to think. Only the effort today."""
    effort: ReasoningEffort

    @classmethod
    def of(cls, effort: Union[ReasoningEffort, str]) -> "ReasoningConfig":
        return cls(ReasoningEffort.of(effort))

    def to_dict(self) -> Dict[str, str]:
        return {"effort": self.effort.value}
