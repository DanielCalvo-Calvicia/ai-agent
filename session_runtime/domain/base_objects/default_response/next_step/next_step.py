from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.default_response.next_step.value_objects.blocking_reason import BlockingReason
from session_runtime.domain.base_objects.default_response.next_step.value_objects.next_step_status import NextStepStatus
from session_runtime.domain.base_objects.default_response.next_step.value_objects.ready_to_execute import ReadyToExecute
from session_runtime.domain.base_objects.default_response.next_step.value_objects.recommended_action import RecommendedAction
from session_runtime.domain.base_objects.default_response.next_step.value_objects.requested_user_input import RequestedUserInput
from session_runtime.domain.base_objects.default_response.next_step.value_objects.retry_action_id import RetryActionId


# Used by: `Response`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `next_step` of the answer schema the models write.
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
        if isinstance(
            requested_user_input,
            str,
        ):          # a text is not a list: it must not be split into letters
            raise InvalidValue(f"requested_user_input must be a list of texts, not {requested_user_input!r}.")
        inputs = list(requested_user_input or [])
        ready_object = None
        if ready_to_execute is not None:
            ready_object = ReadyToExecute(ready_to_execute)

        recommended_action_object = None
        if recommended_action:
            recommended_action_object = RecommendedAction(recommended_action)

        blocking_reason_object = None
        if blocking_reason:
            blocking_reason_object = BlockingReason(blocking_reason)

        requested_user_input_object = None
        if inputs:
            requested_user_input_object = RequestedUserInput(tuple(inputs))

        retry_action_id_object = None
        if retry_action_id:
            retry_action_id_object = RetryActionId(retry_action_id)

        return cls(
            status=NextStepStatus.of(status),
            ready_to_execute=ready_object,
            recommended_action=recommended_action_object,
            blocking_reason=blocking_reason_object,
            requested_user_input=requested_user_input_object,
            retry_action_id=retry_action_id_object,
        )

    @classmethod
    def from_dict(cls, next_step_dict: Mapping[str, Any]) -> "NextStep":
        """A next step from the object the schema describes. A `ready_to_execute` the answer leaves out is false."""
        return cls.of(
            status=next_step_dict.get("status", ""),
            ready_to_execute=next_step_dict.get("ready_to_execute", False),
            recommended_action=next_step_dict.get("recommended_action", ""),
            blocking_reason=next_step_dict.get("blocking_reason", ""),
            requested_user_input=next_step_dict.get("requested_user_input", []),
            retry_action_id=next_step_dict.get("retry_action_id", ""),
        )

    def to_dict(self) -> Dict[str, Any]:
        """The next step as the schema writes it, leaving out what it has not."""
        next_step_dict: Dict[str, Any] = {"status": self.status.value}
        if self.ready_to_execute is not None:
            next_step_dict["ready_to_execute"] = self.ready_to_execute.value
        if self.recommended_action is not None:
            next_step_dict["recommended_action"] = self.recommended_action.value
        if self.blocking_reason is not None:
            next_step_dict["blocking_reason"] = self.blocking_reason.value
        if self.requested_user_input is not None:
            next_step_dict["requested_user_input"] = list(self.requested_user_input.values)
        if self.retry_action_id is not None:
            next_step_dict["retry_action_id"] = self.retry_action_id.value
        return next_step_dict
