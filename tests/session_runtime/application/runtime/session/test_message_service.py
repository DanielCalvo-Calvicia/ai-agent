"""T-10.11: one message from the request to the answer (the cases of `old/tests/test_profile_api.py`, `test_history.py`, `test_failures.py` and `test_motion_flow.py`
about the service)."""
import json

import pytest

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.runtime.messages.messages import STOPPED_TEXT
from session_runtime.domain.operations.failure.apology import UNKNOWN_SESSION_APOLOGY
from tests.application.fakes import FakeSettings
from tests.application.engine.flow.helpers import ASK, EDITED, SAFE, TRIAGE, goal, ok, text, verdict
from tests.application.engine.llm.helpers import HttpError
from tests.application.engine.profile.helpers import NO_ACTIONS, motion
from tests.application.engine.session.helpers import CONFIG, TOKEN, Stack

PLAIN = [ok(**TRIAGE), ok(**NO_ACTIONS), ok(**SAFE), ok(**goal("draft")), ok(**EDITED)]
ASKING = [ok(**{**TRIAGE, **ASK}), text("Which customer do you mean?")]


def _stack(*script, **stack_options):
    stack = Stack(*script, **stack_options)
    stack.start("ann", None, "a chat")
    return stack


# ---- the answer ---------------------------------------------------------------------------------------------------------------------------

def test_a_message_with_none_of_the_new_fields_runs_default_and_gets_today_s_answer():
    answer = _stack(*PLAIN).send("what is the stock of C1?")
    assert (
        answer.success,
        answer.response,
        answer.flow,
        answer.awaiting_user_input,
    ) == (
        True,
        "The final answer.",
        "special",
        False,
    )
    assert answer.profile is None and answer.output is None and answer.pause_id is None and answer.discarded_pause is False and answer.movements == []


def test_a_message_that_names_a_profile_says_which_ran():
    assert _stack(ok(**TRIAGE)).send("m", profile="identification").profile == "identification"


def test_return_full_adds_the_response_of_the_run_and_a_profile_may_make_it_the_default():
    stack = _stack(
        ok(**TRIAGE),
        ok(**TRIAGE),
        ok(**TRIAGE),
    )
    full = stack.send("m", profile="identification", **{"return": "full"})
    assert set(full.output) >= {
        "intent",
        "user_goal",
        "task_category",
    } and "tokens_usage" not in full.output and "raw" not in full.output
    assert stack.send(
        "m",
        profile="identification",
    ).output is not None                       # identification returns `full` by default
    assert stack.send("m", profile="identification", **{"return": "text"}).output is None


def test_a_profile_that_returns_text_by_default_gives_no_output():
    assert _stack(*PLAIN).send("m", profile="special").output is None


def test_the_request_id_is_the_trace_and_the_client_and_the_profile_hash_reach_the_metrics_and_the_report():
    stack = _stack(ok(**TRIAGE))
    stack.send(
        "m",
        profile="identification",
        client="brain",
        request_id="12345678-1234-5678-1234-567812345678",
    )
    record, trace, session, details = stack.reporter.reports[0]
    assert trace == "12345678-1234-5678-1234-567812345678" and session == "a chat" and record.client == "brain" and record.profile == "identification"
    assert record.profile_hash and details.message == "m"


def test_a_request_with_no_id_gets_a_trace_id_from_the_ids_port_and_a_session_with_no_name_is_reported_by_its_id():
    stack = Stack(ok(**TRIAGE))
    stack.start()
    stack.send("m", profile="identification")
    _, trace, session, _ = stack.reporter.reports[0]
    assert trace == "trace-1" and session == "session-1"


# ---- the history ----------------------------------------------------------------------------------------------------------------------------

def test_the_exchange_is_remembered_and_told_to_the_next_message():
    stack = _stack(
        ok(**TRIAGE),
        ok(**TRIAGE),
    )
    stack.send("what is the stock of C1?", profile="identification")
    stack.send("and C2?", profile="identification")
    assert stack.llm.requests[1].message.content.value.startswith("Conversation so far:\nuser: what is the stock of C1?") and len(stack.session().history.entries) == 2


def test_the_session_forgets_the_oldest_requests_beyond_the_limit_of_the_variable():
    stack = _stack(
        *[ok(**TRIAGE)] * 4,
        settings=FakeSettings({"AI_AGENT_HISTORY_TURNS": "2", "AI_AGENT_RETRY_WAIT_SECONDS": "0"}),
    )
    for number in range(4):
        stack.send(f"message {number}", profile="identification")
    assert [entry.message for entry in stack.session().history.entries] == [
        "message 2",
        "message 3",
    ]


def test_a_number_a_profile_sets_for_itself_wins_over_the_variable():
    import dataclasses
    from engine.domain.base_objects.profile.profile import Profile
    from tests.application.engine.session.helpers import TOKEN_HASH
    profile = Profile.from_dict(
        {
            **CONFIG.profiles["identification"].to_dict(),
            "token_sha256": TOKEN_HASH,
            "settings": {"history_turns": 1},
        },
        "identification",
    )
    config = dataclasses.replace(CONFIG, profiles={**CONFIG.profiles, "identification": profile})
    stack = _stack(*[ok(**TRIAGE)] * 3)
    for part in (stack.messages, stack.messages._profiles, stack.messages._runner):
        part._config = config
    for number in range(3):
        stack.send(f"message {number}", profile="identification")
    assert [entry.message for entry in stack.session().history.entries] == ["message 2"]


def test_a_run_with_no_user_goal_adds_no_entry():
    plan = {
        "is_motion_request": True,
        "spoken_reply": "Turning.",
        "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    stack = _stack(motion(plan))
    answer = stack.send("move your left arm", profile="movement")
    assert answer.success and len(answer.movements) == 1 and answer.movements[0].arm == "left" and stack.session().history.entries == []


def test_a_gesture_comes_with_the_movements_and_the_flag():
    stack = _stack(motion({"emotion": "joy", "intensity": 3, "improvised": []}))
    answer = stack.send(
        "I passed!",
        profile="gesture",
        inputs={"reply": "Well done, congratulations!"},
    )
    assert answer.gesture is True and answer.movements and answer.response == "" and answer.flow == "expression"


# ---- requests that are refused -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("message", ["", "   ", "\n\t"])
def test_a_blank_message_is_a_request_that_is_not_valid_and_no_model_is_called(message):
    stack = _stack(*PLAIN)
    answer = stack.send(message)
    assert (
        answer.success,
        answer.error_code,
        answer.message,
    ) == (
        False,
        "INVALID_REQUEST",
        "The request is not valid.",
    ) and stack.llm.requests == []


def test_a_blank_session_id_is_a_request_that_is_not_valid():
    assert _stack().send("hello", session_id="  ").error_code == "INVALID_REQUEST"


def test_a_session_that_does_not_exist_gets_the_old_apology_and_no_model_is_called():
    stack = Stack(*PLAIN)
    answer = stack.send("hello", session_id="nobody")
    assert (
        answer.success,
        answer.error_code,
        answer.message,
        answer.response,
    ) == (
        False,
        "SESSION_NOT_FOUND",
        "Session ID not found.",
        UNKNOWN_SESSION_APOLOGY,
    ) and stack.llm.requests == []


def test_an_unknown_profile_and_a_wrong_token_are_the_same_refusal():
    stack = _stack(*PLAIN)
    for fields in (
        {"profile": "nobody"},
        {"profile": "protected", "token": "wrong"},
        {"profile": "protected", "token": None},
    ):
        answer = stack.send("hello", **fields)
        assert (
            answer.success,
            answer.error_code,
            answer.message,
        ) == (
            False,
            "INVALID_PROFILE",
            "Invalid profile or token.",
        )
    assert stack.llm.requests == []


def test_a_profile_with_the_right_token_runs(capsys):
    stack = _stack(*PLAIN)
    assert stack.send("hello", profile="protected", token=TOKEN).success is True
    assert TOKEN not in capsys.readouterr().out


def test_the_token_of_a_client_is_never_in_the_log(capsys):
    stack = _stack(*PLAIN)
    stack.send("hello", profile="protected", token="the-wrong-token-in-the-log-test")
    assert "the-wrong-token-in-the-log-test" not in capsys.readouterr().out


def test_the_words_of_the_user_and_the_reply_never_reach_the_log(capsys):
    stack = _stack(ok(**TRIAGE))
    stack.send("my-very-private-sentence", profile="identification")
    assert "my-very-private-sentence" not in capsys.readouterr().out


# ---- inputs ---------------------------------------------------------------------------------------------------------------------------------

def test_a_missing_input_is_refused_before_any_model_is_called():
    stack = _stack()
    answer = stack.send("hello", profile="chat")
    assert (
        answer.success,
        answer.error_code,
    ) == (
        False,
        "MISSING_INPUT",
    ) and "user_goal" in answer.message and answer.response == answer.message and stack.llm.requests == []


def test_an_input_the_profile_does_not_take_is_refused():
    answer = _stack().send(
        "hello",
        profile="special",
        inputs={"user_goal": {"summary": "s", "expected_outcome": "o"}},
    )
    assert (answer.success, answer.error_code) == (False, "INVALID_INPUT")


def test_the_inputs_an_earlier_profile_found_start_the_next_one_without_a_second_triage():
    stack = _stack(
        ok(**TRIAGE),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    first = stack.send("what is the stock?", profile="identification", **{"return": "full"})
    second = stack.send(
        "what is the stock?",
        profile="chat",
        inputs={
            "user_goal": first.output["user_goal"],
            "task_category": first.output["task_category"],
        },
    )
    assert second.success and second.response == "The final answer." and second.flow == "conversation"
    phase_names = []
    for report in stack.reporter.reports:
        phase_names.append(report[0].phase_name)
    assert phase_names == [
        "triage_specialist",
        "draft_writer",
        "editor_in_chief",
    ]


# ---- asking the user -------------------------------------------------------------------------------------------------------------------------

def test_a_run_that_asks_a_question_waits_with_a_new_id_and_the_next_message_answers_it():
    stack = _stack(
        *ASKING,
        verdict("answered", "customer C1"),
        *PLAIN,
    )
    first = stack.send("what are the orders?", profile="special")
    assert first.awaiting_user_input is True and first.response == "Which customer do you mean?" and first.pause_id == "pause-1" and stack.session().pause is not None
    second = stack.send("C1", profile="special", pause_id="pause-1")
    assert second.success and second.response == "The final answer." and second.awaiting_user_input is False and second.pause_id is None and stack.session().pause is None


def test_a_legacy_message_waits_without_a_pause_id_and_answers_the_question_as_before():
    stack = _stack(
        *ASKING,
        verdict("answered", "customer C1"),
        *PLAIN,
    )
    first = stack.send("what are the orders?")
    assert first.awaiting_user_input is True and first.pause_id is None and stack.session().pause is not None
    assert stack.send("C1").response == "The final answer."


def test_an_id_that_is_not_the_waiting_one_is_refused_and_the_question_keeps_waiting():
    stack = _stack(*ASKING)
    stack.send("what are the orders?", profile="special")
    answer = stack.send("C1", profile="special", pause_id="pause-9")
    assert (
        answer.success,
        answer.error_code,
    ) == (
        False,
        "PAUSE_NOT_FOUND",
    ) and stack.session().pause.pause_id.value == "pause-1"


def test_the_right_id_with_another_profile_is_a_mismatch_and_the_question_keeps_waiting_with_its_id():
    stack = _stack(*ASKING)
    stack.send("what are the orders?", profile="special")
    answer = stack.send("C1", profile="identification", pause_id="pause-1")
    assert (
        answer.success,
        answer.error_code,
    ) == (
        False,
        "PROFILE_MISMATCH",
    ) and stack.session().pause.pause_id.value == "pause-1"


def test_a_message_with_a_profile_and_no_id_throws_the_waiting_question_away_and_says_so():
    stack = _stack(
        *ASKING,
        ok(**TRIAGE),
    )
    stack.send("what are the orders?", profile="special")
    answer = stack.send("something else", profile="identification")
    assert answer.success and answer.discarded_pause is True and stack.session().pause is None


def test_a_stop_ends_the_question_and_the_session_waits_for_nothing():
    stack = _stack(
        *ASKING,
        verdict("stop"),
    )
    stack.send("what are the orders?", profile="special")
    answer = stack.send("never mind", profile="special", pause_id="pause-1")
    assert answer.response == STOPPED_TEXT and stack.session().pause is None and answer.awaiting_user_input is False


def test_a_question_asked_again_gets_the_same_run_and_a_new_pause_id():
    stack = _stack(
        *ASKING,
        verdict("not_answered", message="I still need the code."),
    )
    stack.send("what are the orders?", profile="special")
    again = stack.send("hmm", profile="special", pause_id="pause-1")
    assert again.awaiting_user_input is True and again.response == "I still need the code." and again.pause_id == "pause-2"


# ---- failures -----------------------------------------------------------------------------------------------------------------------------------

def test_a_failure_gives_an_apology_that_can_be_spoken_and_the_error_code_of_what_happened():
    answer = _stack(HttpError(401)).send("hello", profile="identification")
    assert answer.success is False and answer.error_code == "AUTH" and answer.response.startswith("Sorry, I could not finish your request.")
    assert "did not accept my credentials" in answer.response and "understanding your request" in answer.response and "401" not in answer.response


def test_a_failure_in_the_middle_of_a_run_that_was_waiting_keeps_the_old_question():
    stack = _stack(
        *ASKING,
        HttpError(404),
    )
    stack.send("what are the orders?", profile="special")
    failed = stack.send("C1", profile="special", pause_id="pause-1")
    assert failed.success is False and stack.session().pause is not None and stack.session().pause.pause_id.value == "pause-1"


def test_a_failed_message_is_not_remembered():
    stack = _stack(HttpError(401))
    stack.send("hello", profile="identification")
    assert stack.session().history.entries == []


def test_an_answer_the_domain_refuses_fails_as_a_bad_answer_after_the_retries_with_no_second_model():
    from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
    stack = _stack(*[InvalidValue("the primary intent is not one of the six")] * 3)
    answer = stack.send("hello", profile="identification")
    assert (
        answer.success,
        answer.error_code,
    ) == (
        False,
        "BAD_ANSWER",
    ) and len(stack.llm.requests) == 3


def test_a_message_is_not_a_reason_to_stop_the_service_an_unexpected_error_is_an_unknown_failure():
    stack = _stack(RuntimeError("something nobody planned"))
    answer = stack.send("hello", profile="identification")
    assert answer.success is False and answer.error_code == "UNKNOWN" and "something unexpected went wrong on my side" in answer.response
