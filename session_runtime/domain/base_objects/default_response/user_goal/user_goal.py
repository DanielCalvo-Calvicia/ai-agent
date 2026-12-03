from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.user_goal.value_objects.agent_response import AgentResponse
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.expected_outcome import ExpectedOutcome
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.summary import Summary


# Used by: `Response`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `user_goal` of the answer schema the models write.
@dataclass(frozen=True)
class UserGoal:
    """schema: user_goal. What the user wants (`summary`), the outcome that would satisfy them (`expected_outcome`, written by the triage and kept to the
    end of the run) and the text the agent says to them (`agent_response`: the reply, written by the writers and the editor; blank until then)."""
    summary: Summary
    expected_outcome: ExpectedOutcome
    agent_response: AgentResponse

    @classmethod
    def of(cls, summary: str, expected_outcome: str, agent_response: str = "") -> "UserGoal":
        return cls(
            Summary(summary),
            ExpectedOutcome(expected_outcome),
            AgentResponse(agent_response),
        )

    @classmethod
    def from_dict(cls, goal_dict: Mapping[str, Any]) -> "UserGoal":
        return cls.of(
            goal_dict.get("summary", ""),
            goal_dict.get("expected_outcome", ""),
            goal_dict.get("agent_response", ""),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "summary": self.summary.value,
            "expected_outcome": self.expected_outcome.value,
            "agent_response": self.agent_response.value,
        }
