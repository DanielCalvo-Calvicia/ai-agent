"""T-10.3: the DTOs of the HTTP layer keep the fields and limits of the old ones; the ids and the timestamp are no longer made here (the application may not call uuid or the clock)."""
import pytest
from pydantic import ValidationError

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO


def test_a_request_with_none_of_the_new_fields_is_valid_and_has_no_id_or_timestamp_of_its_own():
    request = MessageReceivedRequestDTO(user_id="user-1", session_id="s", message="hello")
    assert request.speak_movements is True and request.profile is None and request.token is None and request.inputs is None
    assert request.return_ is None and request.pause_id is None and request.client is None
    assert request.request_id is None and request.timestamp is None


def test_the_return_field_is_read_by_its_json_name():
    assert MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="s",
        message="m",
        **{"return": "full"},
    ).return_ == "full"
    with pytest.raises(ValidationError):
        MessageReceivedRequestDTO(
            user_id="user-1",
            session_id="s",
            message="m",
            **{"return": "everything"},
        )


@pytest.mark.parametrize(
    "field, field_value",
    [("profile", "p" * 65), ("token", "t" * 257), ("pause_id", "x" * 65), ("client", "c" * 65)],
)
def test_the_limits_of_the_new_fields(field, field_value):
    with pytest.raises(ValidationError):
        MessageReceivedRequestDTO(
            user_id="user-1",
            session_id="s",
            message="m",
            **{field: field_value},
        )


def test_an_unknown_field_is_refused():
    with pytest.raises(ValidationError):
        MessageReceivedRequestDTO(user_id="user-1", session_id="s", message="m", surprise=1)


def test_the_user_id_has_three_to_128_characters():
    for bad in ("ab", "x" * 129):
        with pytest.raises(ValidationError):
            EndSessionRequestDTO(user_id=bad, session_id="s")


def test_the_token_is_not_in_the_repr():
    assert "secret" not in repr(MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="s",
        message="m",
        token="secret",
    ))


def test_the_start_request_and_the_answers():
    assert StartSessionRequestDTO(user_id="user-1", username="ann").email is None
    assert StartSessionResponseDTO(success=True, session_id="s").error_code is None
    answer = MessageReceivedResponseDTO(
        success=False,
        response="Sorry",
        message="why",
        error_code="X",
    )
    assert answer.movements == [] and answer.gesture is False and answer.awaiting_user_input is False and answer.flow == "" and answer.discarded_pause is False


def test_the_request_id_may_be_given_as_text_and_is_read_as_a_uuid():
    request = EndSessionRequestDTO(
        user_id="user-1",
        session_id="s",
        request_id="12345678-1234-5678-1234-567812345678",
    )
    assert str(request.request_id) == "12345678-1234-5678-1234-567812345678"
