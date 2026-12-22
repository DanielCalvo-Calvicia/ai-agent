"""T-13.4 (ADR-023): what a message writes into the trace from the first request to the answer, through the real app: accepted, the steps, the response, the end; a refusal, a failure, a
pause and its resume; the same request id used twice; and that with the traces off nothing is recorded and the answers do not change."""
from fastapi.testclient import TestClient

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.runtime.trace.helpers.diff_state import diff_state
from session_runtime.application.runtime.trace.helpers.message_events import accepted_event_data
from session_runtime.application.runtime.trace.helpers.plain_state import plain_content, plain_state
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from tests.composition_root.helpers import PLAIN, adapters, app_of
from tests.support.flow import ASK, EDITED, SAFE, TRIAGE, goal, ok, text, verdict

TOKEN = "an-admin-token-for-the-tests"
FIRST_ID = "7d1f2a3b-0000-4000-8000-000000000001"
SECOND_ID = "7d1f2a3b-0000-4000-8000-000000000002"
USER = {"user_id": "user-1", "username": "ann"}
AFTER_THE_ANSWER = [
    verdict("answered", "customer C1"),
    ok(**TRIAGE),
    ok(**{
        "actions": [{"id": "w", "description": "d", "action_type": "analysis"}],
        "next_step": {"status": "proceed"},
    }),
    ok(**SAFE),
    ok(actions=[{"id": "w", "description": "d", "action_type": "analysis", "output": "done"}]),
    ok(**goal("draft")),
    ok(**EDITED),
]


def _app(*script, traces=True):
    settings = {}
    if traces:
        settings = {
            "AI_AGENT_INTERNAL_TRACES": "1",
            "AI_AGENT_ADMIN_TOKEN": TOKEN,
        }
    fakes = adapters(
        *script,
        settings=settings,
        packs=False,
    )
    app = app_of(fakes)
    return TestClient(app), app, fakes


def _session(client):
    return client.post("/session/start", json=USER).json()["data"]["session_id"]


def _send(client, session_id, message="hello", request_id=FIRST_ID, **fields):
    return client.post(
        "/session/message",
        json={
            "user_id": "user-1",
            "session_id": session_id,
            "message": message,
            "request_id": request_id,
            **fields,
        },
    ).json()


def _events(app, trace_id=FIRST_ID):
    return app.state.trace_reader.read_events(trace_id, 0).events


def _types(events):
    types = []
    for event in events:
        types.append(event.event_type)
    return types


def _of_type(events, event_type):
    found = []
    for event in events:
        if event.event_type == event_type:
            found.append(event)
    return found


# ---- a message from request to answer --------------------------------------------------------------------------------------------------------------------------

def test_a_message_with_no_profile_is_recorded_from_its_acceptance_to_its_end():
    client, app, _ = _app(*PLAIN)
    body = _send(
        client,
        _session(client),
        "hola, ¿cómo estás?",
    )
    assert body["status"] == "success"
    events = _events(app)
    types = _types(events)
    assert types[0] == "message_accepted" and types[-2:] == ["response_built", "message_ended"]
    assert types.count("model_call_ended") == 5 and types.count("flow_stopped") == 0
    accepted = events[0].data
    assert accepted["profile"] == "default" and accepted["flow"] == "special" and accepted["resumed"] is False and accepted["snapshot_version"] == 1
    assert accepted["steps"][0] == "triage_specialist" and accepted["steps"][-1] == "editor_in_chief" and len(accepted["profile_hash"]) == 64
    assert accepted["request"]["message"] == "hola, ¿cómo estás?" and "token" not in accepted["request"]
    assert accepted["request"]["request_id"] == FIRST_ID
    assert events[-2].data["response"] == body["data"]["response"] and events[-2].data["flow"] == "special"


def test_the_end_of_the_message_carries_the_sums_of_the_model_calls_and_the_trace_id_is_the_request_id():
    client, app, fakes = _app(*PLAIN)
    _send(
        client,
        _session(client),
    )
    events = _events(app)
    ended = events[-1].data
    calls = _of_type(events, "model_call_ended")
    assert ended["model_calls"] == len(calls) == 5
    assert ended["total_tokens"] == sum(call.data["total_tokens"] for call in calls) == 5 * 15
    assert ended["prompt_tokens"] == 5 * 10 and ended["completion_tokens"] == 5 * 5 and ended["duration_ms"] >= 0
    reported = fakes.capabilities.usage_reporter.reports
    assert len(reported) == 5 and {trace_id for _, trace_id, _, _ in reported} == {FIRST_ID}
    assert [event.sequence for event in events] == list(range(
        1,
        len(events) + 1,
    ))


def test_a_message_that_is_refused_before_any_step_says_so_and_asks_no_model():
    client, app, fakes = _app()
    body = _send(
        client,
        _session(client),
        profile="nobody",
        token="a-profile-token",
    )
    assert body["data"]["error_code"] == "INVALID_PROFILE"
    events = _events(app)
    assert _types(events) == ["flow_stopped", "message_ended"]
    assert events[0].data == {"kind": "refusal", "reason": "INVALID_PROFILE"}
    assert events[1].data["model_calls"] == 0 and fakes.llm.requests == []
    assert "a-profile-token" not in repr(events)


def test_a_message_whose_step_fails_says_where_and_has_no_response():
    client, app, _ = _app(
        RuntimeError("boom"),
        RuntimeError("boom"),
        RuntimeError("boom"),
    )
    body = _send(
        client,
        _session(client),
    )
    assert body["status"] == "error"
    events = _events(app)
    types = _types(events)
    assert types[0] == "message_accepted" and types[-1] == "message_ended" and "response_built" not in types
    stopped = _of_type(events, "flow_stopped")
    assert len(stopped) == 1 and stopped[0].data["kind"] == "failure" and stopped[0].data["step"] == "triage_specialist"
    assert len(_of_type(events, "step_skipped")) == 5


def test_a_question_that_waits_and_its_answer_are_two_messages_the_second_is_marked_resumed():
    client, app, _ = _app(
        ok(**{**TRIAGE, **ASK}),
        text("Which customer do you mean?"),
        *AFTER_THE_ANSWER,
    )
    session_id = _session(client)
    first = _send(client, session_id, "what are the orders?", FIRST_ID)
    assert first["data"]["awaiting_user_input"] is True
    first_events = _events(app, FIRST_ID)
    stopped = _of_type(first_events, "flow_stopped")
    assert len(stopped) == 1 and stopped[0].data["kind"] == "paused" and first_events[0].data["resumed"] is False
    second = _send(client, session_id, "C1", SECOND_ID)
    assert second["data"]["awaiting_user_input"] is False and second["data"]["response"] == "The final answer."
    second_events = _events(app, SECOND_ID)
    assert second_events[0].event_type == "message_accepted" and second_events[0].data["resumed"] is True
    assert second_events[-1].event_type == "message_ended" and _of_type(
        second_events,
        "flow_stopped",
    ) == []


def test_the_same_request_id_used_twice_is_two_runs_and_the_second_has_a_suffix():
    client, app, _ = _app(*PLAIN, *PLAIN)
    session_id = _session(client)
    _send(client, session_id, "one", FIRST_ID)
    _send(client, session_id, "two", FIRST_ID)
    listing = app.state.trace_reader.list_traces(None).traces
    assert [summary.trace_id for summary in listing] == [f"{FIRST_ID}.2", FIRST_ID]
    assert _events(app, f"{FIRST_ID}.2")[0].data["request"]["message"] == "two"
    assert _events(app, FIRST_ID)[0].data["request"]["message"] == "one"


def test_a_message_with_no_request_id_still_gets_a_trace_under_an_id_the_service_made():
    client, app, _ = _app(*PLAIN)
    session_id = _session(client)
    client.post(
        "/session/message",
        json={"user_id": "user-1", "session_id": session_id, "message": "hello"},
    )
    listing = app.state.trace_reader.list_traces(None).traces
    assert len(listing) == 1 and listing[0].status == "ended" and listing[0].profile == "default" and listing[0].event_count > 10


# ---- the traces off ----------------------------------------------------------------------------------------------------------------------------------------------------

def test_with_the_traces_off_nothing_is_recorded_and_the_answers_and_the_prompts_are_the_same():
    on_client, on_app, on_fakes = _app(*PLAIN)
    off_client, off_app, off_fakes = _app(*PLAIN, traces=False)
    on_body = _send(
        on_client,
        _session(on_client),
        "hello",
    )
    off_body = _send(
        off_client,
        _session(off_client),
        "hello",
    )
    assert off_app.state.trace_reader is None and on_app.state.trace_reader is not None
    assert on_body["data"]["response"] == off_body["data"]["response"] and on_body["status"] == off_body["status"] == "success"
    assert len(on_fakes.llm.requests) == len(off_fakes.llm.requests) == 5
    for traced_request, plain_request in zip(on_fakes.llm.requests, off_fakes.llm.requests):
        assert traced_request.message.content.value == plain_request.message.content.value
        assert traced_request.system_prompt.content.value == plain_request.system_prompt.content.value
    assert len(on_fakes.capabilities.usage_reporter.reports) == len(off_fakes.capabilities.usage_reporter.reports) == 5


# ---- the helpers ------------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_accepted_event_never_holds_the_token_of_the_request():
    request = MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="s-1",
        message="hello",
        profile="chat",
        token="a-profile-token-value",
        client="a test",
    )
    accepted = accepted_event_data(
        request,
        "chat",
        "conversation",
        ["draft_writer"],
        3,
        "h" * 64,
        False,
    )
    assert "a-profile-token-value" not in repr(accepted) and accepted["request"]["profile"] == "chat" and accepted["request"]["client"] == "a test"
    assert accepted["steps"] == ["draft_writer"] and accepted["snapshot_version"] == 3


def test_the_difference_of_two_states_lists_what_was_added_changed_and_removed():
    before = {"a": None, "b": 1, "c": {"x": 1}, "d": [1], "e": "same"}
    after = {"a": "new", "b": None, "c": {"x": 2}, "d": [1], "e": "same", "f": 5}
    assert diff_state(before, after) == {
        "added": {"a": "new", "f": 5},
        "changed": {"c": {"before": {"x": 1}, "after": {"x": 2}}},
        "removed": {"b": 1},
    }
    assert diff_state(before, before) == {"added": {}, "changed": {}, "removed": {}}


def test_the_state_is_written_as_plain_data_and_a_thing_that_cannot_be_written_is_its_repr():
    state = FlowState("hello")
    state.take_inputs({"user_goal": None})
    plain = plain_state(state)
    assert plain["message"] == "hello" and plain["user_goal"] is None and plain["history"] == [] and plain["answers"] == []
    assert plain_content(object()).startswith("<object object")
    assert plain_content({"k": (1, 2)}) == {"k": [1, 2]}
