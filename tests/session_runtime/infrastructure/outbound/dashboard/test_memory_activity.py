"""T-13.6 (ADR-023): the counters of the dashboard: per open session and the totals since start by profile, flow, step and model."""
import threading

from session_runtime.infrastructure.outbound.dashboard.memory_activity import MemoryActivity
from tests.support.fakes import FakeClock


def _call(step, model, prompt=10, completion=5, cost=None):
    return {
        "step": step,
        "model": model,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": prompt + completion,
        "cost_usd": cost,
    }


def test_a_session_counts_its_messages_profiles_tokens_and_cost():
    activity = MemoryActivity(FakeClock())
    activity.session_started("s-1")
    activity.message_finished(
        "s-1",
        "chat",
        "conversation",
        [_call("draft_writer", "m-a", cost=0.001), _call("editor", "m-a", cost=0.002)],
        False,
    )
    activity.message_finished(
        "s-1",
        "special",
        "special",
        [_call("triage", "m-b")],
        True,
    )
    session = activity.sessions()["s-1"]
    assert session["started_at"].startswith("2026-11-18T10:00") and session["messages"] == 2 and session["failed_messages"] == 1
    assert session["profiles"] == ["chat", "special"]
    assert (
        session["prompt_tokens"],
        session["completion_tokens"],
        session["total_tokens"],
    ) == (
        30,
        15,
        45,
    )
    assert abs(session["cost_usd"] - 0.003) < 1e-12


def test_a_session_with_no_priced_call_has_no_cost_and_an_ended_session_is_gone():
    activity = MemoryActivity(FakeClock())
    activity.session_started("s-1")
    activity.message_finished(
        "s-1",
        "chat",
        "conversation",
        [_call("draft_writer", "m-a")],
        False,
    )
    assert activity.sessions()["s-1"]["cost_usd"] is None
    activity.session_ended("s-1")
    assert activity.sessions() == {}
    activity.session_ended("s-1")


def test_the_totals_since_start_are_by_profile_flow_step_and_model_and_survive_a_session_that_ended():
    activity = MemoryActivity(FakeClock())
    activity.session_started("s-1")
    activity.message_finished(
        "s-1",
        "chat",
        "conversation",
        [_call("draft_writer", "m-a", cost=0.5), _call("editor", "m-b")],
        False,
    )
    activity.session_ended("s-1")
    activity.message_finished(
        "unknown-session",
        "special",
        "special",
        [_call("triage", "m-a", cost=0.25)],
        False,
    )
    usage = activity.usage()
    assert usage["total"] == {
        "calls": 3,
        "prompt_tokens": 30,
        "completion_tokens": 15,
        "total_tokens": 45,
        "cost_usd": 0.75,
    }
    assert usage["by_profile"]["chat"]["calls"] == 2 and usage["by_profile"]["special"]["calls"] == 1
    assert usage["by_flow"]["conversation"]["total_tokens"] == 30 and usage["by_step"]["triage"]["cost_usd"] == 0.25
    assert usage["by_model"]["m-a"]["calls"] == 2 and usage["by_model"]["m-a"]["cost_usd"] == 0.75 and usage["by_model"]["m-b"]["cost_usd"] is None


def test_what_is_read_is_a_copy():
    activity = MemoryActivity(FakeClock())
    activity.session_started("s-1")
    activity.message_finished(
        "s-1",
        "chat",
        "conversation",
        [_call("draft_writer", "m-a")],
        False,
    )
    activity.sessions()["s-1"]["profiles"].append("changed")
    activity.usage()["total"]["calls"] = 99
    assert activity.sessions()["s-1"]["profiles"] == ["chat"] and activity.usage()["total"]["calls"] == 1


def _finish_many(activity):
    for number in range(100):
        activity.message_finished(
            "s-1",
            "chat",
            "conversation",
            [_call("draft_writer", "m-a")],
            False,
        )


def test_messages_that_finish_at_the_same_time_are_all_counted():
    activity = MemoryActivity(FakeClock())
    activity.session_started("s-1")
    threads = []
    for worker in range(8):
        threads.append(threading.Thread(target=_finish_many, args=(activity,)))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert activity.sessions()["s-1"]["messages"] == 800 and activity.usage()["total"]["calls"] == 800
    assert activity.usage()["total"]["total_tokens"] == 800 * 15
