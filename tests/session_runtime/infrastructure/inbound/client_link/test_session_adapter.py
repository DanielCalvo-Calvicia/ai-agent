"""T-12.19: the door of the session runtime the client calls: it checks the call and passes it to the session service."""
import pytest

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter
from tests.application.engine.flow.helpers import TRIAGE, ok
from tests.application.engine.session.helpers import TOKEN, Stack


def test_a_session_is_started_written_to_and_ended_through_the_door():
    stack = Stack(ok(**TRIAGE))
    door = SessionLinkAdapter(stack.service)
    started = door.start_session(StartSessionRequestDTO(user_id="user-1", username="ann"))
    assert started.success is True and started.session_id == "session-1"
    answer = door.message_received(MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="session-1",
        message="m",
        profile="identification",
        token=TOKEN,
    ))
    assert answer.success is True and answer.profile == "identification"
    ended = door.end_session(EndSessionRequestDTO(user_id="user-1", session_id="session-1"))
    assert ended.success is True and stack.session("session-1") is None


def test_the_door_says_whether_the_service_can_attempt_a_message():
    assert SessionLinkAdapter(Stack(available=True).service).is_available() is True
    assert SessionLinkAdapter(Stack(available=False).service).is_available() is False


def test_each_operation_takes_the_request_of_its_own_kind():
    door = SessionLinkAdapter(Stack().service)
    with pytest.raises(TypeError):
        door.start_session("ann")
    with pytest.raises(TypeError):
        door.end_session({"session_id": "session-1"})
    with pytest.raises(TypeError):
        door.message_received(StartSessionRequestDTO(user_id="user-1", username="ann"))
