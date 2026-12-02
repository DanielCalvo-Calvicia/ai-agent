"""T-13.3 (ADR-023): the trace store keeps the events of the last messages in memory, in order, with bounds; a writer never waits for a reader; a reader that comes late gets the
replay and one that never comes changes nothing."""
import threading
import time

from session_runtime.infrastructure.outbound.trace.memory_trace_store import MemoryTraceStore
from session_runtime.infrastructure.outbound.trace.no_trace import NoTrace
from tests.support.fakes import FakeClock

ACCEPTED = "message_accepted"
STEP_STARTED = "step_started"
ENDED = "message_ended"


def _store(max_messages=50, max_bytes=2_000_000):
    clock = FakeClock()
    return MemoryTraceStore(clock, max_messages, max_bytes), clock


def _sequences(answer):
    sequences = []
    for event in answer["events"]:
        sequences.append(event["sequence"])
    return sequences


# ---- the order and the clock -------------------------------------------------------------------------------------------------------------------------

def test_events_get_the_next_sequence_number_and_the_milliseconds_since_the_message_began():
    store, clock = _store()
    trace = store.begin("m-1", "s-1", "special")
    trace.emit(ACCEPTED, "message", {"profile": "special"})
    clock.advance(0.25)
    trace.emit(STEP_STARTED, "triage/1", {"reads": ["user_message"]}, step="triage", attempt=1)
    answer = store.events_after("m-1", 0)
    assert _sequences(answer) == [
        1,
        2,
    ] and answer["last_sequence"] == 2 and answer["ended"] is False
    first, second = answer["events"]
    assert (first["milliseconds"], second["milliseconds"]) == (0, 250)
    assert (
        second["event_type"],
        second["step"],
        second["attempt"],
        second["node"],
    ) == (
        STEP_STARTED,
        "triage",
        1,
        "triage/1",
    )
    assert second["data"] == {"reads": ["user_message"]} and second["trace_id"] == "m-1"


def test_the_message_is_active_and_knows_its_id():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    assert trace.active is True and trace.trace_id == "m-1"


def test_parallel_writers_get_every_sequence_number_once():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    threads = []
    for worker in range(8):
        threads.append(threading.Thread(
            target=_emit_many,
            args=(trace, worker),
        ))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    answer = store.events_after("m-1", 0)
    assert _sequences(answer) == list(range(1, 8 * 50 + 1))
    assert answer["last_sequence"] == 400


def _emit_many(trace, worker):
    for number in range(50):
        trace.emit(STEP_STARTED, f"w{worker}/{number}", {"n": number})


# ---- readers: late, never, after a sequence number -----------------------------------------------------------------------------------------------------

def test_a_reader_that_comes_late_gets_everything_and_one_with_a_sequence_number_gets_what_is_new():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    for number in range(5):
        trace.emit(STEP_STARTED, f"node/{number}")
    assert _sequences(store.events_after("m-1", 0)) == [1, 2, 3, 4, 5]
    assert _sequences(store.events_after("m-1", 3)) == [4, 5]
    assert _sequences(store.events_after("m-1", 5)) == []


def test_a_reader_that_never_comes_changes_nothing_for_the_writer():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    started = time.monotonic()
    for number in range(2000):
        trace.emit(STEP_STARTED, f"node/{number}", {"text": "x" * 20})
    assert time.monotonic() - started < 5
    assert store.events_after("m-1", 1990)["last_sequence"] >= 1990


def test_an_unknown_message_is_none():
    store, _ = _store()
    assert store.events_after("nobody", 0) is None
    assert store.forget("nobody") == 0


def test_the_message_ended_event_closes_it_and_later_events_are_ignored():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    trace.emit(ACCEPTED, "message")
    trace.emit(ENDED, "message", {"total_ms": 10})
    trace.emit(STEP_STARTED, "late")
    answer = store.events_after("m-1", 0)
    assert answer["ended"] is True and _sequences(answer) == [1, 2]
    assert store.list_traces(None)[0]["status"] == "ended"


# ---- waiting for events ---------------------------------------------------------------------------------------------------------------------------------

def test_a_wait_returns_when_an_event_arrives():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    writer = threading.Timer(
        0.05,
        trace.emit,
        args=(STEP_STARTED, "node/1"),
    )
    writer.start()
    started = time.monotonic()
    answer = store.wait_for_events("m-1", 0, 5.0)
    writer.join()
    assert _sequences(answer) == [1] and time.monotonic() - started < 3


def test_a_wait_times_out_with_no_events_for_a_known_message_and_none_for_an_unknown_one():
    store, _ = _store()
    store.begin("m-1", "s-1", "special")
    assert _sequences(store.wait_for_events("m-1", 0, 0.05)) == []
    assert store.wait_for_events("nobody", 0, 0.05) is None


def test_a_wait_for_a_message_that_begins_later_gets_it():
    store, _ = _store()
    beginner = threading.Timer(
        0.05,
        _begin_and_emit,
        args=(store,),
    )
    beginner.start()
    answer = store.wait_for_events("m-late", 0, 5.0)
    beginner.join()
    assert answer is not None and _sequences(answer) == [1]


def _begin_and_emit(store):
    trace = store.begin("m-late", "s-1", "special")
    trace.emit(ACCEPTED, "message")


def test_a_wait_on_an_ended_message_returns_at_once():
    store, _ = _store()
    trace = store.begin("m-1", "s-1", "special")
    trace.emit(ENDED, "message")
    started = time.monotonic()
    answer = store.wait_for_events("m-1", 1, 5.0)
    assert answer["ended"] is True and time.monotonic() - started < 2


# ---- the bounds ----------------------------------------------------------------------------------------------------------------------------------------

def test_the_oldest_message_is_dropped_when_there_are_too_many():
    store, _ = _store(max_messages=3)
    for number in range(5):
        store.begin(f"m-{number}", "s-1", "special").emit(ACCEPTED, "message")
    names = []
    for summary in store.list_traces(None):
        names.append(summary["trace_id"])
    assert names == ["m-4", "m-3", "m-2"]
    assert store.events_after("m-0", 0) is None


def test_a_value_that_is_too_long_is_cut_and_marked():
    store, _ = _store(max_bytes=4000)
    trace = store.begin("m-1", "s-1", "special")
    trace.emit(STEP_STARTED, "triage", {"answer": "y" * 5000})
    event = store.events_after("m-1", 0)["events"][0]
    assert event["data"]["truncated"] is True and event["data"]["bytes_before"] > 5000
    assert len(event["data"]["preview"]) < 1000


def test_at_the_byte_limit_one_marker_is_kept_and_the_rest_dropped_but_the_end_is_always_kept():
    store, _ = _store(max_bytes=2000)
    trace = store.begin("m-1", "s-1", "special")
    for number in range(200):
        trace.emit(STEP_STARTED, f"node/{number}", {"text": "z" * 100})
    trace.emit(ENDED, "message")
    answer = store.events_after("m-1", 0)
    types = []
    for event in answer["events"]:
        types.append(event["event_type"])
    assert types.count("trace_truncated") == 1 and types[-1] == ENDED and answer["ended"] is True
    assert len(types) < 60


def test_the_same_id_used_twice_is_kept_as_a_new_run_with_a_suffix():
    store, _ = _store()
    first = store.begin("m-1", "s-1", "special")
    second = store.begin("m-1", "s-1", "special")
    third = store.begin("m-1", "s-1", "special")
    assert (first.trace_id, second.trace_id, third.trace_id) == ("m-1", "m-1.2", "m-1.3")
    second.emit(ACCEPTED, "message")
    assert store.events_after(
        "m-1",
        0,
    )["events"] == [] and len(store.events_after(
        "m-1.2",
        0,
    )["events"]) == 1


# ---- listing and deleting ----------------------------------------------------------------------------------------------------------------------------

def test_the_list_is_newest_first_and_can_be_filtered_by_session():
    store, _ = _store()
    store.begin("m-1", "s-1", "chat").emit(ACCEPTED, "message")
    store.begin("m-2", "s-2", "special")
    store.begin("m-3", "s-1", "special")
    everything = store.list_traces(None)
    assert [summary["trace_id"] for summary in everything] == ["m-3", "m-2", "m-1"]
    only_one_session = store.list_traces("s-1")
    assert [summary["trace_id"] for summary in only_one_session] == ["m-3", "m-1"]
    first = only_one_session[1]
    assert (
        first["session_id"],
        first["profile"],
        first["status"],
        first["event_count"],
    ) == (
        "s-1",
        "chat",
        "running",
        1,
    )
    assert first["started_at"].startswith("2026-11-18T10:00")


def test_forget_removes_one_message_or_all_of_them():
    store, _ = _store()
    for number in range(3):
        store.begin(f"m-{number}", "s-1", "special")
    assert store.forget("m-1") == 1 and store.events_after("m-1", 0) is None
    assert store.forget(None) == 2 and store.list_traces(None) == []


# ---- the adapter that does nothing -------------------------------------------------------------------------------------------------------------------

def test_with_the_traces_off_nothing_is_active_and_nothing_is_kept():
    trace = NoTrace().begin("m-1", "s-1", "special")
    assert trace.active is False and trace.trace_id == "m-1"
    trace.emit(ACCEPTED, "message", {"anything": "at all"})
