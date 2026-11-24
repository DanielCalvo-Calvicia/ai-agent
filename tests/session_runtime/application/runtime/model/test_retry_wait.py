"""T-10.5: the wait before the next try (the sleep goes through the clock; the cases of `wait_before_retry` of the old `test_failures.py`)."""
from session_runtime.application.runtime.model.retry_wait import RetryWait
from engine.application.services.settings.agent_settings import AgentSettings
from tests.application.fakes import FakeClock, FakeSettings
from tests.application.engine.llm.helpers import HttpError, Timeout


def _wait(base="1"):
    clock = FakeClock()
    return RetryWait(
        AgentSettings(FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": base})),
        clock,
    ), clock


def test_a_lack_of_capacity_is_waited_for_and_the_wait_doubles_up_to_eight_times_the_base():
    wait, clock = _wait("2")
    for attempt in range(1, 7):
        wait.wait(
            attempt,
            HttpError(429),
        )
    assert clock.sleeps == [
        2,
        4,
        8,
        16,
        16,
        16,
    ] or clock.sleeps == [
        2.0,
        4.0,
        8.0,
        16.0,
        16.0,
        16.0,
    ]


def test_the_timeout_and_the_server_error_are_lack_of_capacity_too():
    wait, clock = _wait("1")
    wait.wait(
        1,
        Timeout(),
    )
    wait.wait(
        1,
        HttpError(503),
    )
    assert clock.sleeps == [1.0, 1.0]


def test_any_other_error_is_not_waited_for():
    wait, clock = _wait("1")
    for error in (HttpError(400), HttpError(401), ValueError("bad answer"), RuntimeError("x")):
        assert wait.wait(1, error) == 0
    assert clock.sleeps == []


def test_a_base_of_zero_means_no_wait():
    wait, clock = _wait("0")
    assert wait.wait(
        1,
        HttpError(429),
    ) == 0 and clock.sleeps == []


def test_it_returns_the_seconds_it_waited():
    wait, _ = _wait("1.5")
    assert wait.wait(
        2,
        HttpError(429),
    ) == 3.0
