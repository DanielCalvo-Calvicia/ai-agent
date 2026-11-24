"""T-10.3: the answer of /session/message from the flow_result of a run (the cases of `message_response_of` of the old code, now from a domain FlowResult)."""
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.mappers.inbound.message.message_response_mapper import message_response_of
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from session_runtime.domain.base_objects.session_objects.movement import Movement


def _request(**changes):
    return MessageReceivedRequestDTO(user_id="user-1", session_id="s", message="hi", **changes)


def test_a_plain_reply():
    answer = message_response_of(
        FlowResult(reply="Hello", flow="conversation"),
        _request(),
        None,
        None,
        False,
    )
    assert (
        answer.success,
        answer.response,
        answer.flow,
        answer.movements,
        answer.gesture,
        answer.awaiting_user_input,
    ) == (
        True,
        "Hello",
        "conversation",
        [],
        False,
        False,
    )
    assert answer.profile is None and answer.output is None and answer.pause_id is None and answer.discarded_pause is False


def test_the_movements_and_the_gesture_flag_are_copied():
    flow_result = FlowResult(
        reply="",
        movements=(Movement("left", 90.0, "forward"), Movement("right", 45.0, "reverse", 0.5)),
        flow="expression",
        gesture=True,
    )
    answer = message_response_of(
        flow_result,
        _request(),
        None,
        None,
        False,
    )
    assert answer.movements == [
        Movement("left", 90.0, "forward"),
        Movement("right", 45.0, "reverse", 0.5),
    ] and answer.gesture is True


def test_a_run_that_waits_for_the_user_is_a_question():
    paused = PausedRun(
        FlowState(message="m"),
        1,
        PauseKind.INPUT,
        "Which customer?",
        ["customer"],
        "special",
    )
    answer = message_response_of(
        FlowResult(reply="Which customer?", paused=paused, flow="special"),
        _request(profile="special", token="t"),
        "pause-1",
        None,
        False,
    )
    assert answer.awaiting_user_input is True and answer.pause_id == "pause-1" and answer.profile == "special"


def test_the_output_and_a_discarded_question_are_carried():
    answer = message_response_of(
        FlowResult(reply="x", flow="special"),
        _request(profile="p"),
        None,
        {"user_goal": {"summary": "s"}},
        True,
    )
    assert answer.output == {"user_goal": {"summary": "s"}} and answer.discarded_pause is True


def test_the_token_of_the_client_is_not_in_the_answer():
    answer = message_response_of(
        FlowResult(reply="x"),
        _request(profile="p", token="secret-token"),
        None,
        None,
        False,
    )
    assert "secret-token" not in answer.model_dump_json()
