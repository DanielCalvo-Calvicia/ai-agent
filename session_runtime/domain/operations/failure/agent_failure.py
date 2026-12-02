from typing import Optional, Union

from session_runtime.domain.operations.failure.apology import STEP_ACTIVITIES, apology, explanation_of, kind_of
from engine.domain.operations.failure.failure_kind import FailureKind


# Used by: `FlowRunner`, `StepAttempts`, `RecordingModelCaller`, `ModelCaller`, `MessageService`, `ActionExecutor`, `apology_for_unexpected()`; the tests also
# use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/step_attempts.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/model/model_caller.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/steps/code/action_executor.py,
# session_runtime/domain/operations/failure/agent_failure.py
# Used for: A step could not be completed.
class AgentFailure(Exception):
    """A step could not be completed. Carries what the user is told: its kind and the step that failed (by name), never the text of the error that caused it."""

    kind: FailureKind
    step: Optional[str]
    cause: Optional[BaseException]

    def __init__(self, kind: Union[FailureKind, str], step: Optional[str] = None, cause: Optional[BaseException] = None) -> None:
        self.kind = kind_of(kind)
        self.step = step
        self.cause = cause
        if step is not None:
            activity = STEP_ACTIVITIES.get(step, "working")
        else:
            activity = "working"
        if cause:
            cause_text = f": {type(cause).__name__}"
        else:
            cause_text = ""
        super().__init__(f"{self.kind.value} while {activity}" + cause_text)

    def apology(self) -> str:
        return apology(self.kind, self.step)

    def explanation(self) -> str:
        """Short text for the failed step: what happened and why."""
        return explanation_of(self.kind)


def apology_for_unexpected(error: BaseException) -> str:
    """The apology for any error: the specific one for an AgentFailure, a general one otherwise."""
    if isinstance(error, AgentFailure):
        return error.apology()
    return apology(FailureKind.UNKNOWN)
