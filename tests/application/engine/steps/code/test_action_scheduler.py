"""T-10.7: how the ready actions run (the cases of `old/tests/test_parallel_actions.py`)."""
import contextvars
import threading

import pytest

from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.steps.code.action_executor import settle_ready_actions
from tests.application.fakes import FakeSettings
from tests.application.engine.steps.code.helpers import action, tool_action


class _Scheduler:
    """Runs `settle_ready_actions` with a fixed limit, as the executor does with the limit of the tool settings."""

    _parallel_limit: int

    def __init__(self, parallel_limit):
        self._parallel_limit = parallel_limit

    def settle_all(self, ready_actions, settle_action):
        settle_ready_actions(ready_actions, settle_action, self._parallel_limit)


def _scheduler(limit):
    return _Scheduler(AgentSettings(FakeSettings({"AI_AGENT_PARALLEL_ACTIONS": str(limit)})).parallel_actions())


def test_with_one_every_action_runs_in_plan_order_on_the_same_thread():
    seen, threads = [], set()

    def settle(planned_action):
        seen.append(planned_action.id.value)
        threads.add(threading.get_ident())

    _scheduler(1).settle_all(
        [action("a"), tool_action("b"), action("c")],
        settle,
    )
    assert seen == ["a", "b", "c"] and threads == {threading.get_ident()}


def test_independent_actions_run_at_the_same_time_when_the_limit_allows():
    barrier = threading.Barrier(2, timeout=5)

    def settle(planned_action):
        barrier.wait()

    _scheduler(2).settle_all(
        [action("a"), action("b")],
        settle,
    )       # a second one that never comes would break the barrier


def test_the_limit_is_the_most_that_run_together():
    running, peak, lock = 0, 0, threading.Lock()
    gate = threading.Event()

    def settle(planned_action):
        nonlocal running, peak
        with lock:
            running += 1
            peak = max(peak, running)
        gate.wait(0.2)
        with lock:
            running -= 1

    _scheduler(2).settle_all(
        [action(str(number)) for number in range(6)],
        settle,
    )
    assert peak == 2


def test_the_tool_calls_never_run_together_and_run_after_the_others():
    order, threads = [], {}

    def settle(planned_action):
        order.append(planned_action.id.value)
        threads.setdefault(
            planned_action.id.value,
            threading.get_ident(),
        )

    _scheduler(4).settle_all(
        [tool_action("t1"), action("a"), tool_action("t2"), action("b")],
        settle,
    )
    assert order[-2:] == [
        "t1",
        "t2",
    ] and set(order[:2]) == {
        "a",
        "b",
    } and threads["t1"] == threads["t2"] == threading.get_ident()


def test_a_single_independent_action_runs_on_the_caller_thread_even_with_a_limit():
    threads = []

    def settle(planned_action):
        threads.append(threading.get_ident())

    _scheduler(4).settle_all(
        [action("a"), tool_action("t")],
        settle,
    )
    assert threads == [threading.get_ident()] * 2


def test_every_action_runs_exactly_once():
    ran = []
    lock = threading.Lock()
    planned = []
    for number in range(9):
        if number % 2:
            planned.append(action(str(number)))
        else:
            planned.append(tool_action(str(number)))

    def settle(planned_action):
        lock.acquire()
        ran.append(planned_action.id.value)
        lock.release()

    _scheduler(3).settle_all(
        planned,
        settle,
    )
    assert sorted(ran) == sorted(str(number) for number in range(9))


def test_the_threads_start_in_a_copy_of_the_context_so_the_tool_activity_reaches_them():
    context_variable = contextvars.ContextVar("x", default="unset")
    context_variable.set("from the caller")
    seen = []
    barrier = threading.Barrier(2, timeout=5)

    def settle(planned_action):
        barrier.wait()
        seen.append(context_variable.get())

    _scheduler(2).settle_all(
        [action("a"), action("b")],
        settle,
    )
    assert seen == ["from the caller"] * 2


def test_an_error_in_a_thread_comes_back_to_the_caller():
    def settle(planned_action):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        _scheduler(2).settle_all(
            [action("a"), action("b")],
            settle,
        )


def test_a_limit_that_is_not_a_number_is_one_after_another():
    seen = []

    def settle(planned_action):
        seen.append(planned_action.id.value)

    _scheduler("many").settle_all(
        [action("a"), action("b")],
        settle,
    )
    assert seen == ["a", "b"]
