from domain.base_objects._shared.value_objects.value_enum import ValueEnum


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
