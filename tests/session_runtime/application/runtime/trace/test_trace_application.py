"""T-13.3 (ADR-023): what the application does with the trace: the secrets are taken out of every event BEFORE the store keeps it (`redact_data`, `RedactingTrace`) and the client reads
the store as its own plain data (`TraceReaderService`)."""
import copy

import pytest

from session_runtime.application.runtime.trace.helpers.redact_data import REDACTED, redact_data
from session_runtime.application.runtime.trace.redacting_trace import RedactingTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType
from session_runtime.application.runtime.trace.trace_reader_service import TraceReaderService
from session_runtime.infrastructure.outbound.trace.memory_trace_store import MemoryTraceStore
from tests.support.fakes import FakeClock

ADMIN_TOKEN = "an-admin-token-for-the-tests"
PROVIDER_KEY = "sk-provider-key-0123456789"
SECRETS = (ADMIN_TOKEN, PROVIDER_KEY)


# ---- redact_data -------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "key",
    [
        "token",
        "access_token",
        "api_key",
        "apiKey",
        "X-Api-Key",
        "secret",
        "client_secret",
        "password",
        "Authorization",
        "authorization",
        "bearer",
        "cookie",
    ],
)
def test_a_value_under_a_key_that_ends_like_a_secret_is_redacted(key):
    assert redact_data({key: "anything"}, ()) == {key: REDACTED}


@pytest.mark.parametrize(
    "key",
    [
        "total_tokens",
        "prompt_tokens",
        "completion_tokens",
        "max_tokens",
        "token_count",
        "message",
        "user_goal",
        "tool_name",
        "tries",
        "outcome",
    ],
)
def test_a_counter_or_an_ordinary_field_is_not_touched(key):
    assert redact_data({key: "kept"}, ()) == {key: "kept"}


def test_a_secret_value_inside_a_text_is_replaced_wherever_it_is():
    arguments = {
        "url": f"https://example.test/path?key={PROVIDER_KEY}&x=1",
        "headers": [f"Bearer {ADMIN_TOKEN}", "plain"],
        "nested": {"deep": (f"a {PROVIDER_KEY} b",)},
    }
    redacted = redact_data(arguments, SECRETS)
    text = repr(redacted)
    assert ADMIN_TOKEN not in text and PROVIDER_KEY not in text
    assert redacted["url"] == f"https://example.test/path?key={REDACTED}&x=1" and redacted["headers"][1] == "plain"


def test_the_words_of_the_user_and_a_tool_answer_are_kept():
    event = {
        "user_message": "¿dónde está el pedido 4411 de Ana Pérez?",
        "tool_answer": "returned=1 | customer=Ana Pérez | city=Girona",
        "total_tokens": 812,
    }
    assert redact_data(event, SECRETS) == event


def test_a_short_value_is_not_taken_for_a_secret():
    assert redact_data({"text": "yes it is 1 on"}, ("1", "on", "yes")) == {"text": "yes it is 1 on"}


def test_the_input_is_not_changed_and_numbers_and_none_pass():
    original = {"token": "abc", "list": [1, None, {"password": "p"}], "number": 3}
    snapshot = copy.deepcopy(original)
    redacted = redact_data(original, ())
    assert original == snapshot
    assert redacted == {"token": REDACTED, "list": [1, None, {"password": REDACTED}], "number": 3}


# ---- the trace with the secrets taken out ----------------------------------------------------------------------------------------------------------------

def _redacting(store_secrets=SECRETS):
    store = MemoryTraceStore(
        FakeClock(),
        50,
        2_000_000,
    )
    return store, RedactingTrace(store, store_secrets)


def test_a_secret_is_never_stored():
    store, trace = _redacting()
    message = trace.begin("m-1", "s-1", "special")
    message.emit(
        TraceEventType.MESSAGE_ACCEPTED.value,
        "message",
        {
            "request": {
                "message": "hola",
                "token": "profile-token-value",
                "profile": "special",
            },
            "note": f"sent with {ADMIN_TOKEN}",
        },
    )
    message.emit(
        TraceEventType.TOOL_CALL_ENDED.value,
        "project_manager/1/tool/1",
        {
            "arguments": {"Authorization": f"Bearer {PROVIDER_KEY}"},
            "answer": "ok",
        },
    )
    stored = repr(store.events_after("m-1", 0))
    assert "profile-token-value" not in stored and ADMIN_TOKEN not in stored and PROVIDER_KEY not in stored
    assert "hola" in stored and REDACTED in stored


def test_the_redacting_trace_reports_the_id_and_the_activity_of_the_trace_it_wraps():
    _, trace = _redacting()
    message = trace.begin("m-1", "s-1", "special")
    assert message.trace_id == "m-1" and message.active is True


def test_an_event_without_data_is_kept_with_empty_data():
    store, trace = _redacting()
    trace.begin("m-1", "s-1", "special").emit("message_accepted", "message")
    assert store.events_after("m-1", 0)["events"][0]["data"] == {}


def test_every_type_of_event_is_written_with_its_value():
    assert TraceEventType.STEP_STATE_WRITTEN.value == "step_state_written"
    assert len(TraceEventType) == len({event_type.value for event_type in TraceEventType}) == 17


# ---- what the client reads ---------------------------------------------------------------------------------------------------------------------------

def _reader_with_two_messages():
    store = MemoryTraceStore(
        FakeClock(),
        50,
        2_000_000,
    )
    first = store.begin("m-1", "s-1", "chat")
    first.emit("message_accepted", "message", {"profile": "chat"})
    first.emit("message_ended", "message", {"total_ms": 5})
    store.begin("m-2", "s-2", "special").emit("message_accepted", "message")
    return TraceReaderService(store)


def test_the_list_is_the_clients_own_data_newest_first():
    listing = _reader_with_two_messages().list_traces(None)
    assert [summary.trace_id for summary in listing.traces] == ["m-2", "m-1"]
    second = listing.traces[1]
    assert (
        second.session_id,
        second.profile,
        second.status,
        second.event_count,
    ) == (
        "s-1",
        "chat",
        "ended",
        2,
    )
    assert [summary.trace_id for summary in _reader_with_two_messages().list_traces("s-2").traces] == ["m-2"]


def test_the_events_after_a_sequence_number_are_the_clients_own_data():
    reader = _reader_with_two_messages()
    answer = reader.read_events("m-1", 1)
    assert answer.found is True and answer.ended is True and answer.last_sequence == 2
    assert len(answer.events) == 1
    event = answer.events[0]
    assert (
        event.sequence,
        event.event_type,
        event.node,
        event.data,
    ) == (
        2,
        "message_ended",
        "message",
        {"total_ms": 5},
    )


def test_an_unknown_message_is_not_found():
    answer = _reader_with_two_messages().read_events("nobody", 0)
    assert (
        answer.found,
        answer.ended,
        answer.last_sequence,
        answer.events,
    ) == (
        False,
        False,
        0,
        (),
    )
    assert _reader_with_two_messages().wait_for_events("nobody", 0, 0.01).found is False


def test_a_wait_gives_the_events_and_a_deletion_says_how_many():
    reader = _reader_with_two_messages()
    assert len(reader.wait_for_events("m-2", 0, 0.5).events) == 1
    assert reader.forget("m-2").count == 1 and reader.forget(None).count == 1 and reader.forget(None).count == 0
