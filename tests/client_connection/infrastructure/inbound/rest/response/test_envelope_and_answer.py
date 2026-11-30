"""The envelope, the correlation id and the data of the message answer."""
import json
from types import SimpleNamespace

from shared_logging import continue_trace

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from client_connection.application.mappers.inbound.http_request_mapper import current_correlation_id, with_correlation_id
from client_connection.infrastructure.inbound.rest.response.envelope import Envelope
from client_connection.application.mappers.outbound.message_answer import MessageAnswer
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement

TRACE_ID = "0af7651916cd43dd8448eb211c80319c"
TRACEPARENT = f"00-{TRACE_ID}-b7ad6b7169203331-01"


def _body(response):
    return json.loads(response.body)


def test_a_success_is_an_envelope_with_status_success_and_http_200():
    response = Envelope.success("health", "ok", {"a": 1})
    body = _body(response)
    assert response.status_code == 200 and (
        body["action"],
        body["status"],
        body["status_code"],
        body["message"],
    ) == (
        "health",
        "success",
        200,
        "ok",
    ) and body["data"] == {"a": 1}


def test_a_request_that_was_understood_but_not_carried_out_is_an_error_status_with_http_200_and_its_data():
    response = Envelope.success("message_received", "no", {"success": False}, ok=False)
    body = _body(response)
    assert response.status_code == 200 and body["status"] == "error" and body["data"] == {"success": False}


def test_a_failure_is_http_500():
    response = Envelope.failure("start_session", "Failed to start session: boom")
    assert response.status_code == 500 and _body(response)["status"] == "error"


def test_the_correlation_id_the_client_sent_is_kept_and_the_request_is_not_changed():
    request = EndSessionRequestDTO(user_id="user-1", session_id="s", correlation_id="mine")
    assert with_correlation_id(request) is request


def test_without_one_the_request_gets_the_id_of_the_trace_it_belongs_to():
    request = EndSessionRequestDTO(user_id="user-1", session_id="s")
    with continue_trace({"traceparent": TRACEPARENT}, "POST /session/end"):
        filled = with_correlation_id(request)
    assert filled.correlation_id == TRACE_ID and request.correlation_id is None and filled.session_id == "s"


def test_outside_a_trace_there_is_no_id_and_the_request_comes_back_as_it_is():
    request = EndSessionRequestDTO(user_id="user-1", session_id="s")
    assert current_correlation_id() is None and with_correlation_id(request) is request


def _result(**changes):
    values = dict(
        success=True,
        response="hello",
        message="ok",
        error_code=None,
        movements=[],
        awaiting_user_input=False,
        flow="special",
        gesture=False,
    )
    values.update(changes)
    return MessageReceivedResponseDTO(**values)


def test_a_plain_answer_has_exactly_the_fields_of_the_contract():
    assert MessageAnswer.data_of(_result()) == {
        "success": True,
        "response": "hello",
        "message": "ok",
        "error_code": None,
        "directives": (),
        "awaiting_user_input": False,
        "flow": "special",
        "gesture": False,
    }


def test_the_fields_of_a_profile_request_are_there_only_when_they_apply():
    answer_data = MessageAnswer.data_of(_result(
        profile="identification",
        output={"a": 1},
        pause_id="pause-1",
        discarded_pause=True,
    ))
    assert (
        answer_data["profile"],
        answer_data["output"],
        answer_data["pause_id"],
        answer_data["discarded_pause"],
    ) == (
        "identification",
        {"a": 1},
        "pause-1",
        True,
    )
    plain = MessageAnswer.data_of(_result())
    assert not {"profile", "output", "pause_id", "discarded_pause"} & set(plain)


def test_the_movements_become_directives_in_order_with_their_pause():
    answer_data = MessageAnswer.data_of(_result(
        movements=[Movement("left", 90, "forward"), Movement("right", -45, "reverse", 1.5)],
        gesture=True,
    ))
    directive_tuples = []
    for directive in answer_data["directives"]:
        directive_tuples.append((
            directive["arm"],
            directive["degrees"],
            directive["direction"],
            directive["pause_seconds"],
        ))
    assert directive_tuples == [
        ("left", 90, "forward", 0.0),
        ("right", -45, "reverse", 1.5),
    ] and answer_data["gesture"] is True


def test_an_empty_flow_is_none():
    assert MessageAnswer.data_of(_result(flow=""))["flow"] is None
