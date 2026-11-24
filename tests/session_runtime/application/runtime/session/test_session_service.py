"""T-10.11: start, end, message and availability (the cases of `old/tests/test_session_fastapi.py` and `test_history.py` about the service)."""
from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from tests.application.engine.session.helpers import Stack


def test_a_session_is_started_with_an_id_from_the_ids_port():
    stack = Stack()
    answer = stack.start("ann", "ann@example.com", "Monday chat")
    assert (
        answer.success,
        answer.session_id,
        answer.message,
        answer.error_code,
    ) == (
        True,
        "session-1",
        "Session started successfully.",
        None,
    )
    assert stack.session().user.username.value == "ann" and stack.session().name.value == "Monday chat"


def test_two_sessions_have_two_ids_and_a_blank_name_or_email_is_none():
    stack = Stack()
    assert stack.start().session_id == "session-1" and stack.start(
        email="  ",
        name="   ",
    ).session_id == "session-2"
    assert stack.session("session-2").name is None and stack.session("session-2").user.email is None


def test_a_username_or_an_email_the_domain_refuses_is_a_request_that_is_not_valid_and_no_session_is_made():
    stack = Stack()
    for username, email in (("   ", None), ("", None), ("ann", "not-an-email"), ("ann", "a b@c")):
        answer = stack.start(username, email)
        assert (
            answer.success,
            answer.session_id,
            answer.error_code,
            answer.message,
        ) == (
            False,
            "",
            "INVALID_REQUEST",
            "The request is not valid.",
        )
    assert stack.session("session-1") is None


def test_the_error_of_a_refused_start_never_repeats_what_the_client_sent():
    answer = Stack().start("ann", "private-person-with-no-at-sign")
    assert "private-person" not in answer.message


def test_a_session_is_ended_once():
    stack = Stack()
    stack.start()
    first = stack.service.end_session(EndSessionRequestDTO(
        user_id="user-1",
        session_id="session-1",
    ))
    second = stack.service.end_session(EndSessionRequestDTO(
        user_id="user-1",
        session_id="session-1",
    ))
    assert (first.success, first.message) == (True, "Session ended successfully.")
    assert (
        second.success,
        second.error_code,
        second.message,
    ) == (
        False,
        "SESSION_NOT_FOUND",
        "Session ID not found.",
    )


def test_a_message_goes_to_the_message_service():
    from tests.application.engine.flow.helpers import TRIAGE, ok
    stack = Stack(ok(**TRIAGE))
    stack.start()
    answer = stack.send("what is the stock?", profile="identification")
    assert answer.success is True and answer.flow == "identification"


def test_the_service_is_available_when_a_provider_is_configured_and_no_model_is_called():
    assert Stack(available=True).service.is_available() is True
    stack = Stack(available=False)
    assert stack.service.is_available() is False and stack.llm.requests == []
