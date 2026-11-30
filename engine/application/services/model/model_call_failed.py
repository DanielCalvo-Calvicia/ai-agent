from typing import Optional

from engine.domain.operations.failure.failure_kind import FailureKind


# Used by: `ModelCallService`; the tests also use it.
# Path: engine/application/services/model/model_call_service.py
# Used for: The error of ONE call to a model, with its kind (`FailureKind`).
class ModelCallFailed(Exception):
    """The error of ONE call to a model, with its kind (`FailureKind`). The error of the provider is `cause`; its `status_code` is copied so a rule that reads it still can."""

    kind: FailureKind
    cause: BaseException
    status_code: Optional[int]

    def __init__(self, kind: FailureKind, cause: BaseException) -> None:
        super().__init__(f"{kind.value}: {type(cause).__name__}")
        self.kind = kind
        self.cause = cause
        self.status_code = getattr(cause, "status_code", None)
