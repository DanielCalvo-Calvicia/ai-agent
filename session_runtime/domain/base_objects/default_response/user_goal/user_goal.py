from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.user_goal.value_objects.expected_outcome import ExpectedOutcome
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.summary import Summary


# Used by: `Response`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `user_goal` of the answer schema the models write.
@dataclass(frozen=True)
class UserGoal:
    """schema: user_goal. What the user wants (`summary`) and the text that answers it (`expected_outcome`): the reply the robot says."""
    summary: Summary
    expected_outcome: ExpectedOutcome

    @classmethod
    def of(cls, summary: str, expected_outcome: str) -> "UserGoal":
        return cls(
            Summary(summary),
            ExpectedOutcome(expected_outcome),
        )

    @classmethod
    def from_dict(cls, goal_dict: Mapping[str, Any]) -> "UserGoal":
        return cls.of(
            goal_dict.get("summary", ""),
            goal_dict.get("expected_outcome", ""),
        )

    def to_dict(self) -> Dict[str, str]:
        return {"summary": self.summary.value, "expected_outcome": self.expected_outcome.value}
