from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.llm.response.next_step.value_objects.blocking_reason import BlockingReason
from domain.base_objects.llm.response.next_step.value_objects.next_step_status import NextStepStatus
from domain.base_objects.llm.response.next_step.value_objects.ready_to_execute import ReadyToExecute
from domain.base_objects.llm.response.next_step.value_objects.recommended_action import RecommendedAction
from domain.base_objects.llm.response.next_step.value_objects.requested_user_input import RequestedUserInput
from domain.base_objects.llm.response.next_step.value_objects.retry_action_id import RetryActionId


@dataclass(frozen=True)
class NextStep:
    """schema: next_step. The control flow of a run: its `status` says whether to go on, ask the user, retry or stop.

    Only the status is always there; the rest is None when the answer leaves it empty. `retry_action_id` is not in the repr: the repr of
    a NextStep used to be pasted into some messages and that one did not appear in them.
    """
    status: NextStepStatus
    ready_to_execute: Optional[ReadyToExecute] = None
    recommended_action: Optional[RecommendedAction] = None
    blocking_reason: Optional[BlockingReason] = None
    requested_user_input: Optional[RequestedUserInput] = None
    retry_action_id: Optional[RetryActionId] = field(default=None, repr=False)

    @classmethod
    def of(cls, status: str, ready_to_execute: Optional[bool] = None, recommended_action: Optional[str] = None,
           blocking_reason: Optional[str] = None, requested_user_input: Optional[Iterable[str]] = None,
           retry_action_id: Optional[str] = None) -> "NextStep":
        """A next step from plain values. A text or a list that is empty, and a `ready_to_execute` that is None, give no object."""
        if isinstance(requested_user_input, str):          # a text is not a list: it must not be split into letters
            raise InvalidValue(f"requested_user_input must be a list of texts, not {requested_user_input!r}.")
        inputs = list(requested_user_input or [])
        return cls(
            status=NextStepStatus.of(status),
            ready_to_execute=ReadyToExecute(ready_to_execute) if ready_to_execute is not None else None,
            recommended_action=RecommendedAction(recommended_action) if recommended_action else None,
            blocking_reason=BlockingReason(blocking_reason) if blocking_reason else None,
            requested_user_input=RequestedUserInput(tuple(inputs)) if inputs else None,
            retry_action_id=RetryActionId(retry_action_id) if retry_action_id else None,
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NextStep":
        """A next step from the object the schema describes. A `ready_to_execute` the answer leaves out is false."""
        return cls.of(
            status=data.get("status", ""),
            ready_to_execute=data.get("ready_to_execute", False),
            recommended_action=data.get("recommended_action", ""),
            blocking_reason=data.get("blocking_reason", ""),
            requested_user_input=data.get("requested_user_input", []),
            retry_action_id=data.get("retry_action_id", ""),
        )

    def to_dict(self) -> Dict[str, Any]:
        """The next step as the schema writes it, leaving out what it has not."""
        data: Dict[str, Any] = {"status": self.status.value}
        if self.ready_to_execute is not None:
            data["ready_to_execute"] = self.ready_to_execute.value
        if self.recommended_action is not None:
            data["recommended_action"] = self.recommended_action.value
        if self.blocking_reason is not None:
            data["blocking_reason"] = self.blocking_reason.value
        if self.requested_user_input is not None:
            data["requested_user_input"] = list(self.requested_user_input.values)
        if self.retry_action_id is not None:
            data["retry_action_id"] = self.retry_action_id.value
        return data
