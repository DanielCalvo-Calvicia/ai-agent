"""T-10.11: what a message does to the waiting question (the five pause cases of `old/tests/test_profile_api.py`)."""
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.runtime.flow.helpers import resolve_waiting_question as pause_gate_module
from session_runtime.application.runtime.flow.helpers.resolve_waiting_question import resolve_waiting_question
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause import Pause
from session_runtime.domain.base_objects.session_objects.session.session import Session
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal

SPECIAL = ProfileName("special")
RUN = PausedRun(
    FlowState(message="m"),
    1,
    PauseKind.INPUT,
    "Which?",
    [],
    "special",
)


def _session(waiting=True):
    session = Session.start("s", "ann")
    if waiting:
        session.wait_for(Pause(
            RUN,
            PauseId("pause-1"),
            SPECIAL,
        ))
    return session


def _request(profile=None, pause_id=None):
    return MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="s",
        message="m",
        profile=profile,
        pause_id=pause_id,
    )


def test_the_right_id_and_the_same_profile_resume_the_run():
    assert resolve_waiting_question(
        _session(),
        _request("special", "pause-1"),
        SPECIAL,
    ).run is RUN


def test_an_id_that_is_not_the_waiting_one_or_nothing_waiting_is_not_found():
    for session, pause_id in ((_session(), "pause-9"), (_session(False), "pause-1")):
        assert resolve_waiting_question(
            session,
            _request("special", pause_id),
            SPECIAL,
        ).refusal is PauseRefusal.PAUSE_NOT_FOUND


def test_a_blank_id_cannot_be_the_waiting_one():
    for blank in ("", "   "):
        assert resolve_waiting_question(
            _session(),
            _request("special", blank),
            SPECIAL,
        ).refusal is PauseRefusal.PAUSE_NOT_FOUND


def test_the_right_id_with_another_profile_is_a_mismatch_and_the_run_stays_paused():
    session = _session()
    assert resolve_waiting_question(
        session,
        _request("identification", "pause-1"),
        ProfileName("identification"),
    ).refusal is PauseRefusal.PROFILE_MISMATCH
    assert session.waiting_run is RUN


def test_no_id_and_nothing_waiting_is_nothing():
    resolution = resolve_waiting_question(
        _session(False),
        _request("special"),
        SPECIAL,
    )
    assert resolution.run is None and not resolution.discarded and resolution.refusal is None


def test_no_id_with_a_profile_named_throws_the_waiting_question_away_and_logs_it_without_a_word_of_the_user(monkeypatch):
    lines = []

    class _Logger:
        def warning(self, message, **fields):
            lines.append((message, fields))

    monkeypatch.setattr(
        pause_gate_module,
        "logger",
        _Logger(),
    )
    resolution = resolve_waiting_question(
        _session(),
        _request("special"),
        SPECIAL,
    )
    assert resolution.discarded is True and resolution.run is None
    assert lines == [(
        "A waiting question was discarded: the message had no pause_id",
        {"session_id": "s"},
    )]


def test_a_legacy_message_with_no_profile_and_no_id_answers_the_question_as_before():
    assert resolve_waiting_question(
        _session(),
        _request(),
        SPECIAL,
    ).run is RUN
