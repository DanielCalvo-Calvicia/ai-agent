"""T-10.4: the ambient channel between the MCP adapter and the step that runs (D8): the cases of the old `tool_failures` and `tool_wait_budget` modules,
and the thread rule the parallel executor relies on."""
import contextvars
import threading
from concurrent.futures import ThreadPoolExecutor

from engine.application.dtos.outbound.tools import ToolCallRecord
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity


def _call(name="t"):
    return ToolCallRecord.of(name, "ok", 3)


def test_it_answers_every_call_of_the_engines_tool_activity_port():
    """The runtime does not import the engine's port: it has the same calls, and the composition root gives it to the engine's MCP adapter as an argument."""
    activity = ContextToolActivity()
    for name in sorted(ToolActivityPort.__abstractmethods__):
        assert callable(getattr(activity, name)), name


def test_nothing_happens_when_nobody_is_watching():
    activity = ContextToolActivity()
    activity.report_call(_call())
    activity.report_final_failure()
    activity.spend_wait_seconds(5)
    assert activity.remaining_wait_seconds() is None


def test_an_attempt_collects_the_calls_and_the_final_failure():
    activity = ContextToolActivity()
    with activity.watch_attempt() as failures:
        activity.report_call(_call("a"))
        activity.report_call(_call("b"))
        assert failures.final is False
        activity.report_final_failure()
    assert [recorded.tool for recorded in failures.calls] == ["a", "b"] and failures.final is True


def test_after_the_attempt_nothing_is_collected_and_a_new_attempt_starts_clean():
    activity = ContextToolActivity()
    with activity.watch_attempt() as first:
        activity.report_call(_call())
    activity.report_call(_call("late"))
    with activity.watch_attempt() as second:
        pass
    assert len(first.calls) == 1 and second.calls == [] and second.final is False


def test_an_attempt_inside_an_attempt_reports_to_the_inner_one_and_the_outer_gets_it_back():
    activity = ContextToolActivity()
    with activity.watch_attempt() as outer:
        with activity.watch_attempt() as inner:
            activity.report_call(_call("inner"))
        activity.report_call(_call("outer"))
    assert [recorded.tool for recorded in inner.calls] == ["inner"] and [recorded.tool for recorded in outer.calls] == ["outer"]


def test_two_activities_do_not_share_what_they_watch():
    first, second = ContextToolActivity(), ContextToolActivity()
    with first.watch_attempt() as failures:
        second.report_call(_call())
    assert failures.calls == []


def test_a_thread_started_with_copy_context_reports_into_the_same_attempt():
    activity = ContextToolActivity()
    with activity.watch_attempt() as failures:
        thread = threading.Thread(
            target=contextvars.copy_context().run,
            args=(activity.report_call, _call("from-thread")),
        )
        thread.start()
        thread.join()
    assert [recorded.tool for recorded in failures.calls] == ["from-thread"]


def test_a_thread_started_without_it_reports_into_nothing():
    activity = ContextToolActivity()
    with activity.watch_attempt() as failures:
        thread = threading.Thread(
            target=activity.report_call,
            args=(_call("lost"),),
        )
        thread.start()
        thread.join()
    assert failures.calls == []


def test_the_wait_budget_shrinks_as_it_is_spent_and_never_goes_below_zero():
    activity = ContextToolActivity()
    with activity.wait_budget(10) as budget:
        assert activity.remaining_wait_seconds() == 10
        activity.spend_wait_seconds(4)
        activity.spend_wait_seconds(-3)                 # a negative time spends nothing
        assert activity.remaining_wait_seconds() == 6 and budget.remaining() == 6
        activity.spend_wait_seconds(100)
        assert activity.remaining_wait_seconds() == 0
    assert activity.remaining_wait_seconds() is None


def test_the_budget_is_shared_by_the_threads_of_one_message_and_adds_up_exactly():
    activity = ContextToolActivity()
    with activity.wait_budget(1000):
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(
                contextvars.copy_context().run,
                activity.spend_wait_seconds,
                1.0,
            ) for _ in range(200)]
            for future in futures:
                future.result()
        assert activity.remaining_wait_seconds() == 800


def test_a_budget_inside_a_budget_is_its_own_and_the_outer_one_comes_back():
    activity = ContextToolActivity()
    with activity.wait_budget(10):
        with activity.wait_budget(2):
            activity.spend_wait_seconds(1)
            assert activity.remaining_wait_seconds() == 1
        assert activity.remaining_wait_seconds() == 10
