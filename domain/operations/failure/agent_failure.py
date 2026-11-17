from typing import Optional, Union

from domain.operations.failure.apology import STEP_ACTIVITIES, apology, explanation_of, kind_of
from domain.operations.failure.failure_kind import FailureKind


class AgentFailure(Exception):
    """A step could not be completed. Carries what the user is told: its kind and the step that failed (by name), never the text of the error that caused it."""

    def __init__(self, kind: Union[FailureKind, str], step: Optional[str] = None, cause: Optional[BaseException] = None) -> None:
        self.kind = kind_of(kind)
        self.step = step
        self.cause = cause
        activity = STEP_ACTIVITIES.get(step, "working") if step is not None else "working"
        super().__init__(f"{self.kind.value} while {activity}" + (f": {type(cause).__name__}" if cause else ""))

    def apology(self) -> str:
        return apology(self.kind, self.step)

    def explanation(self) -> str:
        """Short text for the failed step: what happened and why."""
        return explanation_of(self.kind)


def apology_for_unexpected(error: BaseException) -> str:
    """The apology for any error: the specific one for an AgentFailure, a general one otherwise."""
    return error.apology() if isinstance(error, AgentFailure) else apology(FailureKind.UNKNOWN)
