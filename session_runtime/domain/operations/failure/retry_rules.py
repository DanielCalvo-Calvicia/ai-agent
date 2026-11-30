from engine.domain.operations.failure.classify_failure import classify_failure
from engine.domain.operations.failure.failure_kind import FailureKind

NOT_WORTH_RETRYING = (
    400,
    401,
    403,
    404,
)      # HTTP statuses that will not get better by asking again
MAX_WAIT_FACTOR = 8                            # the wait doubles on every try, up to this many times the base wait


def worth_retrying(error: BaseException) -> bool:
    return getattr(error, "status_code", None) not in NOT_WORTH_RETRYING


def capacity_problem(error: BaseException) -> bool:
    """The provider is out of capacity or unreachable for now (429, any 5xx, a timeout, no connection): another model may answer."""
    status = getattr(error, "status_code", None)
    if status == 429 or (isinstance(
        status,
        int,
    ) and not isinstance(
        status,
        bool,
    ) and status >= 500):
        return True
    return classify_failure(error) in (FailureKind.TIMEOUT, FailureKind.CONNECTION)


def daily_quota_used_up(error: BaseException) -> bool:
    """A 429 that says the quota of the DAY is gone (Google: "requests per day"): waiting seconds cannot help, so go to the next model."""
    text = str(error).lower()
    return getattr(error, "status_code", None) == 429 and ("per day" in text or "perday" in text)


def seconds_to_wait(attempt: int, error: BaseException, base_wait: float) -> float:
    """How long to wait before try number `attempt` + 1: only after a lack of capacity (never for any other error), doubling on every try up to
    `MAX_WAIT_FACTOR` times `base_wait`. 0 when `base_wait` is 0. The sleep itself, and the variable that holds `base_wait`, are the application's."""
    if base_wait <= 0 or not capacity_problem(error):
        return 0.0
    return min(base_wait * (2 ** (attempt - 1)), base_wait * MAX_WAIT_FACTOR)
