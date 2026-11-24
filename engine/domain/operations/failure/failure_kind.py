from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `StepAttempts`, `AgentFailure`, `apology_for_unexpected()`, `apology()`, `apology`, `explanation_of()`, `kind_of()`, `classify_failure()`,
# `capacity_problem()`; the tests also use it.
# Path: session_runtime/application/runtime/flow/step_attempts.py, session_runtime/domain/operations/failure/agent_failure.py, session_runtime/domain/operations/failure/apology.py,
# engine/domain/operations/failure/classify_failure.py, session_runtime/domain/operations/failure/retry_rules.py
# Used for: The categories of what can go wrong in a message.
class FailureKind(ValueEnum):
    """The categories of what can go wrong in a message. Each has an explanation and an apology (`apology.py`); `unknown` is the one for anything else."""
    CONNECTION = "connection"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    AUTH = "auth"
    NOT_FOUND = "not_found"
    BAD_REQUEST = "bad_request"
    BAD_ANSWER = "bad_answer"
    REPORTED_ERROR = "reported_error"
    UNKNOWN = "unknown"
