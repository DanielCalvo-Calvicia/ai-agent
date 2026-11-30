from engine.domain.operations.failure.failure_kind import FailureKind


def classify_failure(error: BaseException) -> FailureKind:
    """The category of an error, from what it is and, for HTTP errors, its status code."""
    status = getattr(error, "status_code", None)

    if status == 429:
        return FailureKind.RATE_LIMIT
    if status in (401, 403):
        return FailureKind.AUTH
    if status == 404:
        return FailureKind.NOT_FOUND
    if status == 400:
        return FailureKind.BAD_REQUEST

    name = type(error).__name__
    if "Timeout" in name:
        return FailureKind.TIMEOUT
    if "Connection" in name or isinstance(error, (ConnectionError, OSError)):
        return FailureKind.CONNECTION
    if isinstance(
        error,
        (ValueError, TypeError, KeyError),
    ):         # includes JSONDecodeError and the validation errors of the domain
        return FailureKind.BAD_ANSWER

    return FailureKind.UNKNOWN
