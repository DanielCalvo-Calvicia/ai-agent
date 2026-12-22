"""The routes of the service as the client sees them (ported from `old/tests/test_session_fastapi.py` and the HTTP part of `test_profile_api.py`): the real app over fakes, a
scripted model, no network."""
import pytest

from tests.composition_root.helpers import PLAIN, client
from tests.support.flow import ok, TRIAGE

START = {
    "user_id": "user-1",
    "username": "ann",
    "email": "ann@example.com",
    "session_name": "a chat",
}


def _started(*script, **client_options):
    test_client = client(*script, **client_options)
    session_id = test_client.post("/session/start", json=START).json()["data"]["session_id"]
    return test_client, session_id


def _message(test_client, session_id, message="what is the stock of C1?", **fields):
    return test_client.post(
        "/session/message",
        json={"user_id": "user-1", "session_id": session_id, "message": message, **fields},
    )


# ---- health -------------------------------------------------------------------------------------------------------------------------------------

def test_health_answers_with_no_model_call():
    test_client = client()
    body = test_client.get("/health").json()
    assert (
        body["status"],
        body["data"]["healthy"],
    ) == (
        "success",
        True,
    ) and test_client.app.state is not None


def test_available_says_whether_a_model_is_configured_and_never_calls_one():
    assert client(available=True).get("/available").json()["data"]["is_available"] is True
    body = client(available=False).get("/available").json()
    assert body["data"]["is_available"] is False and "provider" in body["data"]["reason"]


def test_the_docs_and_the_openapi_file_are_served_only_with_their_switch():
    without_switch = client()
    assert without_switch.get("/openapi.json").status_code == 404 and without_switch.get("/docs").status_code == 404
    test_client = client(settings={"AI_AGENT_INTERNAL_DOCS": "1"})
    assert test_client.get("/openapi.json").status_code == 200 and test_client.get("/docs").status_code == 200
    paths = test_client.get("/openapi.json").json()["paths"]
    assert {
        "/session/start",
        "/session/message",
        "/session/end",
        "/health",
        "/available",
    } <= set(paths)


# ---- start and end ------------------------------------------------------------------------------------------------------------------------------

def test_start_session_success():
    body = client().post("/session/start", json=START).json()
    assert (
        body["action"],
        body["status"],
        body["status_code"],
    ) == (
        "start_session",
        "success",
        200,
    )
    assert body["data"]["success"] is True and body["data"]["session_id"] == "session-1" and body["data"]["error_code"] is None


def test_start_session_without_email_and_session_name():
    assert client().post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    ).json()["data"]["success"] is True


def test_start_multiple_sessions_have_their_own_ids():
    test_client = client()
    ids = set()
    for _ in range(3):
        started_id = test_client.post("/session/start", json=START).json()["data"]["session_id"]
        ids.add(started_id)
    assert len(ids) == 3


@pytest.mark.parametrize(
    "body",
    [
        {"user_id": "user-1"},
        {"username": "ann"},
        {"user_id": "ab", "username": "ann"},
        {"user_id": "user-1", "username": "ann", "unknown": 1},
    ],
)
def test_a_request_with_a_missing_or_wrong_field_is_422(body):
    assert client().post("/session/start", json=body).status_code == 422


def test_a_username_the_domain_refuses_is_invalid_request_and_a_clear_message():
    body = client().post("/session/start", json={**START, "username": "   ", "email": None}).json()
    assert body["data"]["success"] is False and body["data"]["error_code"] == "INVALID_REQUEST" and body["data"]["session_id"] == ""


def test_end_session_success_then_not_found():
    test_client, session_id = _started()
    first = test_client.post(
        "/session/end",
        json={"user_id": "user-1", "session_id": session_id},
    ).json()
    again = test_client.post(
        "/session/end",
        json={"user_id": "user-1", "session_id": session_id},
    ).json()
    assert first["data"]["success"] is True and again["data"]["success"] is False and again["data"]["error_code"] == "SESSION_NOT_FOUND"


def test_end_session_missing_session_id_is_422():
    assert client().post("/session/end", json={"user_id": "user-1"}).status_code == 422


# ---- messages -----------------------------------------------------------------------------------------------------------------------------------

def test_a_message_gets_the_answer_of_the_default_profile_as_it_always_did():
    test_client, session_id = _started(
        *PLAIN,
        packs=False,
    )
    body = _message(test_client, session_id).json()
    assert (body["action"], body["status"]) == ("message_received", "success")
    assert body["data"] == {
        "success": True,
        "response": "The final answer.",
        "message": body["data"]["message"],
        "error_code": None,
        "directives": [],
        "awaiting_user_input": False,
        "flow": "special",
        "gesture": False,
    }


def test_a_message_that_names_a_profile_says_which_ran():
    test_client, session_id = _started(*PLAIN)
    response_data = _message(test_client, session_id, profile="default-default").json()["data"]
    assert response_data["profile"] == "default-default" and response_data["success"] is True


def test_a_message_with_no_profile_is_refused_when_the_service_runs_on_packs():
    test_client, session_id = _started()
    response_data = _message(test_client, session_id).json()["data"]
    assert response_data["error_code"] == "PROFILE_REQUIRED" and response_data["success"] is False


def test_a_profile_that_needs_a_token_is_refused_without_one():
    test_client, session_id = _started()
    response_data = _message(test_client, session_id, profile="identification").json()["data"]
    assert response_data["error_code"] == "INVALID_PROFILE" and response_data["success"] is False


def test_multiple_messages_in_the_same_session_work():
    test_client, session_id = _started(
        *PLAIN,
        *PLAIN,
        packs=False,
    )
    successes = []
    for _ in range(2):
        successes.append(_message(test_client, session_id).json()["data"]["success"])
    assert successes == [True, True]


def test_a_message_for_an_unknown_session_is_an_error_status_with_session_not_found_and_an_apology():
    body = _message(
        client(),
        "no-such-session",
    ).json()
    assert body["status"] == "error" and body["data"]["error_code"] == "SESSION_NOT_FOUND" and body["data"]["response"]


def test_a_message_after_the_session_ended_is_session_not_found():
    test_client, session_id = _started()
    test_client.post("/session/end", json={"user_id": "user-1", "session_id": session_id})
    assert _message(test_client, session_id).json()["data"]["error_code"] == "SESSION_NOT_FOUND"


@pytest.mark.parametrize(
    "fields",
    [{"message": None}, {"session_id": None}, {"unknown": 1}, {"return": "everything"}],
)
def test_a_message_with_a_missing_or_wrong_field_is_422(fields):
    body = {"user_id": "user-1", "session_id": "s", "message": "m", **fields}
    present_fields = {}
    for field_name, field_value in body.items():
        if field_value is not None:
            present_fields[field_name] = field_value
    body = present_fields
    assert client().post("/session/message", json=body).status_code == 422


def test_a_blank_message_is_invalid_request_and_no_model_is_called():
    test_client, session_id = _started()
    response_data = _message(test_client, session_id, message="   ").json()["data"]
    assert response_data["error_code"] == "INVALID_REQUEST" and response_data["success"] is False and response_data["response"]


def test_an_unknown_profile_and_a_wrong_token_get_the_same_generic_answer():
    test_client, session_id = _started()
    unknown = _message(test_client, session_id, profile="nope", token="x").json()["data"]
    wrong = _message(
        test_client,
        session_id,
        profile="identification",
        token="wrong",
    ).json()["data"]
    assert unknown["error_code"] == wrong["error_code"] == "INVALID_PROFILE" and unknown["response"] == wrong["response"]


def test_a_failing_model_is_a_real_failure_and_never_a_reconnect_signal():
    test_client, session_id = _started(*[RuntimeError("boom")] * 30)
    body = _message(test_client, session_id).json()
    assert body["status"] == "error" and body["data"]["success"] is False and body["data"]["error_code"] not in (
        None,
        "SESSION_NOT_FOUND",
    ) and body["data"]["response"]
