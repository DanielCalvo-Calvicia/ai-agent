from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.response.user_goal.value_objects.expected_outcome import ExpectedOutcome
from domain.base_objects.llm.response.user_goal.value_objects.summary import Summary


@dataclass(frozen=True)
class UserGoal:
    """schema: user_goal. What the user wants (`summary`) and the text that answers it (`expected_outcome`): the reply the robot says."""
    summary: Summary
    expected_outcome: ExpectedOutcome

    @classmethod
    def of(cls, summary: str, expected_outcome: str) -> "UserGoal":
        return cls(Summary(summary), ExpectedOutcome(expected_outcome))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UserGoal":
        return cls.of(data.get("summary", ""), data.get("expected_outcome", ""))

    def to_dict(self) -> Dict[str, str]:
        return {"summary": self.summary.value, "expected_outcome": self.expected_outcome.value}
