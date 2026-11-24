"""T-09.8: the session (base_objects/session). Ported from old/tests/test_history.py (what a session remembers, the messages the steps read, the Response of a
run) and from the pause cases of old/tests/test_profile_api.py (`SessionService._question`); the service, HTTP and `pause_id` generation cases are application."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from session_runtime.domain.base_objects.default_response.response import Response
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from engine.domain.base_objects.mcp.value_objects.tool_outcome import ToolOutcome
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.domain.base_objects.session_objects.session import Session
from session_runtime.domain.base_objects.session_objects.session.entities.history import History
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause import Pause
from session_runtime.domain.base_objects.session_objects.session.entities.session_metrics import SessionMetrics
from session_runtime.domain.base_objects.session_objects.session.errors.session_not_found import SessionNotFound
from session_runtime.domain.base_objects.session_objects.session.value_objects.history_entry import HistoryEntry
from engine.domain.base_objects.settings.value_objects.history_limit import DEFAULT_HISTORY_TURNS, HistoryLimit
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_resolution import PauseResolution
from session_runtime.domain.base_objects.session_objects.session.value_objects.session_id import SessionId
from session_runtime.domain.base_objects.session_objects.session.value_objects.session_name import SessionName

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}
ANSWER = {
    "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
    "user_goal": {"summary": "s", "expected_outcome": "o"},
    "task_category": {"domain": "data", "type": "analysis", "complexity": "low"},
    "actions": [{"id": "a1", "description": "d", "action_type": "analysis"}],
    "next_step": {"ready_to_execute": True, "status": "proceed", "recommended_action": "go"},
}


def pairs(messages):
    return [(message.role, message.content.value) for message in messages]


def old_remember(history, user_text, reply, max_turns):
    """What `UserSession.remember` did when the session kept text pairs: the reference of old/tests/test_history.py."""
    history.append((Role.USER, user_text))
    if reply.strip():
        history.append((Role.ASSISTANT, reply))
    keep = 2 * max(max_turns, 0)
    if len(history) > keep:
        del history[:len(history) - keep]


class TestSmallValues:
    def test_ids_and_names_are_texts_that_are_not_blank(self):
        assert SessionId("abc").value == "abc" and PauseId("a" * 32).value == "a" * 32
        for cls, label in ((SessionId, "Session id"), (PauseId, "Pause id")):
            for bad in ("", "  ", None, 3):
                with pytest.raises(InvalidValue, match=f"{label} cannot be empty"):
                    cls(bad)

    def test_a_blank_session_name_is_no_name(self):
        assert SessionName.of("Chat 1").value == "Chat 1" and SessionName.of("  Chat 1 ").value == "Chat 1"
        assert SessionName.of(None) is None and SessionName.of("") is None and SessionName.of("   ") is None and SessionName.of(5) is None

    def test_the_history_limit_is_a_whole_number_of_zero_or_more(self):
        assert HistoryLimit().turns == DEFAULT_HISTORY_TURNS == 6 and HistoryLimit(0).turns == 0
        for bad in (-1, 2.5, "3", True, None):
            with pytest.raises(InvalidValue, match="whole number, zero or more"):
                HistoryLimit(bad)

    def test_the_two_refusals(self):
        assert [refusal.value for refusal in PauseRefusal] == [
            "pause_not_found",
            "profile_mismatch",
        ]


class TestHistoryEntry:
    def test_it_keeps_the_words_the_reply_and_the_response(self):
        response = Response.from_model_json(ANSWER, USAGE)
        entry = HistoryEntry("hi", "hello", response)
        assert entry.message == "hi" and entry.reply == "hello" and entry.response is response and HistoryEntry(
            "hi",
            "",
        ).response is None

    @pytest.mark.parametrize(
        "message, reply, response, text",
        [
            ("", "r", None, "message of a history entry cannot be empty"),
            ("  ", "r", None, "cannot be empty"),
            (None, "r", None, "cannot be empty"),
            ("m", None, None, "reply of a history entry must be a text"),
            ("m", 3, None, "reply of a history entry must be a text"),
            ("m", "r", {"user_goal": 1}, "must be a Response or nothing"),
        ],
    )
    def test_a_wrong_one_is_refused(self, message, reply, response, text):
        with pytest.raises(InvalidValue, match=text):
            HistoryEntry(message, reply, response)

    def test_an_entry_cannot_be_changed(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            HistoryEntry("hi", "hello").reply = "other"


class TestTheMessagesAreTheSameAsBefore:
    @pytest.mark.parametrize("turns", [1, 2, 3, 6])
    def test_every_exchange_with_a_reply_reads_as_the_text_pairs_did(self, turns):
        history, old = History(), []
        for turn_number in range(9):
            history.remember(
                f"question {turn_number}",
                f"answer {turn_number}",
                HistoryLimit(turns),
            )
            old_remember(old, f"question {turn_number}", f"answer {turn_number}", turns)
            assert pairs(history.messages()) == old

    def test_an_exchange_with_no_reply_is_only_the_users_message(self):
        history = History()
        history.remember(
            "hello",
            "  ",
            HistoryLimit(3),
        )
        assert pairs(history.messages()) == [(Role.USER, "hello")]

    def test_the_session_keeps_the_last_n_requests_not_the_last_2n_messages(self):
        history = History()
        for turn_number in range(4):
            history.remember(
                f"q{turn_number}",
                "" if turn_number % 2 else f"a{turn_number}",
                HistoryLimit(2),
            )       # a request with no reply is still one request
        assert [entry.message for entry in history.entries] == ["q2", "q3"]

    def test_zero_turns_keeps_nothing(self):
        history = History()
        history.remember(
            "hi",
            "hello",
            HistoryLimit(0),
        )
        assert history.entries == [] and history.messages() == []

    def test_the_messages_are_a_new_list_each_time_so_a_step_cannot_change_the_session(self):
        history = History()
        history.remember(
            "hi",
            "hello",
            HistoryLimit(3),
        )
        history.messages().append(None)
        assert len(history.messages()) == 2

    def test_the_messages_of_nothing_are_nothing(self):
        assert History().messages() == []

    def test_the_response_stays_with_its_entry(self):
        response = Response.from_model_json(ANSWER, USAGE)
        history = History()
        history.remember(
            "hi",
            "hello",
            HistoryLimit(3),
            response,
        )
        assert history.entries[0].response is response

    def test_a_lower_limit_forgets_what_was_kept_before(self):
        history = History()
        for turn_number in range(5):
            history.remember(
                f"q{turn_number}",
                "a",
                HistoryLimit(5),
            )
        history.remember(
            "q5",
            "a",
            HistoryLimit(2),
        )
        assert [entry.message for entry in history.entries] == ["q4", "q5"]

    def test_two_histories_do_not_share_their_entries(self):
        first, second = History(), History()
        first.remember(
            "hi",
            "hello",
            HistoryLimit(3),
        )
        assert second.entries == []


class TestTheResponseOfARun:
    def _classified(self):
        state = FlowState(message="hello")
        state.load_from(Response.from_model_json(ANSWER, USAGE))
        return FlowResult(reply="", state=state)

    def test_a_run_with_a_user_goal_gives_a_response_with_every_field_of_the_state(self):
        classified_result = self._classified()
        response = classified_result.as_response()
        assert isinstance(response, Response)
        assert response.user_goal is classified_result.state.user_goal and response.task_category is classified_result.state.task_category
        assert response.intent is classified_result.state.intent and response.next_step is classified_result.state.next_step

    def test_a_run_with_no_user_goal_gives_none(self):
        assert FlowResult(
            reply="x",
            state=FlowState(message="hello"),
        ).as_response() is None

    def test_a_run_of_plain_code_with_no_state_gives_none(self):
        assert FlowResult(reply="x").as_response() is None


def _pause(pause_id="p" * 32, profile="special"):
    run = PausedRun(
        FlowState(message="Which city?"),
        1,
        PauseKind.INPUT,
        "Which city?",
        ["city"],
        "special",
    )
    return Pause(
        run,
        PauseId(pause_id),
        ProfileName(profile),
    )


class TestPause:
    def test_it_keeps_the_run_the_id_and_the_profile_together(self):
        pause = _pause()
        assert pause.run.question == "Which city?" and pause.pause_id == PauseId("p" * 32) and pause.profile == ProfileName("special")

    def test_each_part_must_be_the_right_object(self):
        good = _pause()
        with pytest.raises(InvalidValue):
            Pause(good.run, good.pause_id, "special")
        with pytest.raises(InvalidValue):
            Pause(good.run, "p" * 32, good.profile)
        with pytest.raises(InvalidValue):
            Pause("run", good.pause_id, good.profile)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            _pause().profile = ProfileName("chat")


SPECIAL, CHAT = ProfileName("special"), ProfileName("chat")


def resolve(waiting, request_pause_id, profile, profile_named):
    """What a message does to the question a session waits for: the session holds `waiting` (or nothing) and decides."""
    session = Session.start("s", "u")
    if waiting is not None:
        session.wait_for(waiting)
    return session.resolve_pause(request_pause_id, profile, profile_named)
RIGHT_ID = PauseId("p" * 32)


class TestResolvePause:
    """The five cases of `SessionService._question`, plus the one that follows from them."""

    def test_an_id_with_nothing_waiting_is_not_found(self):
        assert resolve(
            None,
            RIGHT_ID,
            SPECIAL,
            True,
        ) == PauseResolution(refusal=PauseRefusal.PAUSE_NOT_FOUND)

    def test_an_id_that_is_not_the_waiting_one_is_not_found(self):
        assert resolve(
            _pause(),
            PauseId("0" * 32),
            SPECIAL,
            True,
        ).refusal is PauseRefusal.PAUSE_NOT_FOUND

    def test_the_right_id_and_another_profile_is_a_mismatch_and_the_run_stays_paused(self):
        waiting = _pause()
        resolution = resolve(waiting, RIGHT_ID, CHAT, True)
        assert resolution.refusal is PauseRefusal.PROFILE_MISMATCH and resolution.run is None and not resolution.discarded
        assert waiting.run is not None                                      # nothing was consumed

    def test_the_right_id_and_the_same_profile_resumes_the_run(self):
        waiting = _pause()
        assert resolve(waiting, RIGHT_ID, SPECIAL, True) == PauseResolution(run=waiting.run)

    def test_the_right_id_resumes_whether_or_not_the_profile_was_named_in_the_request(self):
        waiting = _pause()
        assert resolve(waiting, RIGHT_ID, SPECIAL, False).run is waiting.run

    def test_no_id_and_nothing_waiting_is_nothing(self):
        assert resolve(
            None,
            None,
            SPECIAL,
            True,
        ) == PauseResolution() == resolve(
            None,
            None,
            SPECIAL,
            False,
        )

    def test_no_id_and_a_profile_named_discards_the_waiting_question(self):
        resolution = resolve(
            _pause(),
            None,
            SPECIAL,
            True,
        )
        assert resolution == PauseResolution(discarded=True) and resolution.run is None

    def test_no_id_and_no_profile_named_is_a_legacy_request_and_answers_the_question(self):
        waiting = _pause()
        assert resolve(
            waiting,
            None,
            ProfileName("default"),
            False,
        ).run is waiting.run

    def test_a_legacy_request_answers_whatever_profile_it_will_run(self):
        waiting = _pause(profile="special")
        assert resolve(waiting, None, CHAT, False).run is waiting.run


class TestPauseResolution:
    def test_it_is_nothing_by_default(self):
        resolution = PauseResolution()
        assert resolution.run is None and resolution.discarded is False and resolution.refusal is None

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"refusal": PauseRefusal.PAUSE_NOT_FOUND, "discarded": True},
            {"discarded": True, "run": "run"},
            {"refusal": "pause_not_found"},
            {"discarded": 1},
        ],
    )
    def test_a_contradiction_or_a_wrong_type_is_refused(self, kwargs):
        if kwargs.get("run") == "run":
            kwargs = {**kwargs, "run": _pause().run}
        with pytest.raises(InvalidValue):
            PauseResolution(**kwargs)

    def test_a_refusal_never_comes_with_a_run(self):
        with pytest.raises(InvalidValue, match="does not resume it"):
            PauseResolution(
                run=_pause().run,
                refusal=PauseRefusal.PROFILE_MISMATCH,
            )


class TestSession:
    def test_it_is_started_from_the_plain_values_of_a_request(self):
        session = Session.start("s1", "ana", "ana@example.com", "Chat 1")
        assert session.session_id == SessionId("s1") and session.user.username.value == "ana" and session.user.email.value == "ana@example.com"
        assert session.name == SessionName("Chat 1") and session.history.entries == [] and session.pause is None and session.waiting_run is None

    def test_a_blank_email_or_name_counts_as_none(self):
        session = Session.start("s1", "ana", "  ", " ")
        assert session.user.email is None and session.name is None
        assert Session.start("s1", "ana").name is None

    def test_a_session_needs_an_id_and_a_user(self):
        good = Session.start("s1", "ana")
        with pytest.raises(InvalidValue, match="SessionId"):
            Session("s1", good.user)
        with pytest.raises(InvalidValue, match="User"):
            Session(good.session_id, "ana")
        with pytest.raises(InvalidValue):
            Session.start("", "ana")
        with pytest.raises(InvalidValue):
            Session.start("s1", "")

    def test_it_remembers_the_last_requests_and_reads_them_as_messages(self):
        session = Session.start("s1", "ana")
        for turn_number in range(4):
            session.remember(
                f"q{turn_number}",
                f"a{turn_number}",
                HistoryLimit(2),
            )
        assert pairs(session.messages()) == [
            (Role.USER, "q2"),
            (Role.ASSISTANT, "a2"),
            (Role.USER, "q3"),
            (Role.ASSISTANT, "a3"),
        ]

    def test_it_waits_for_a_question_and_stops_waiting(self):
        session = Session.start("s1", "ana")
        pause = _pause()
        session.wait_for(pause)
        assert session.pause is pause and session.waiting_run is pause.run
        newer = _pause("n" * 32)
        session.wait_for(newer)
        assert session.pause is newer                                       # a new question replaces the old one
        session.stop_waiting()
        assert session.pause is None and session.waiting_run is None

    def test_the_answer_of_a_session_resolves_against_its_own_pause(self):
        session = Session.start("s1", "ana")
        session.wait_for(_pause())
        assert session.resolve_pause(RIGHT_ID, SPECIAL, True).run is session.waiting_run

    def test_two_sessions_do_not_share_their_history(self):
        first, second = Session.start("a", "u"), Session.start("b", "u")
        first.remember(
            "hi",
            "hello",
            HistoryLimit(3),
        )
        assert second.history.entries == []


class TestSessionNotFound:
    def test_it_says_which_session_and_is_a_key_error(self):
        error = SessionNotFound("abc")
        assert error.session_id == "abc" and str(error) == "session 'abc' not found" and isinstance(
            error,
            KeyError,
        )


def _record(request_id="r1"):
    return RequestRecord(request_id, 1, "triage_specialist", "gemini-3.1-flash-lite", 10, 5, 15)


class TestSessionMetrics:
    def test_it_holds_the_records_in_order(self):
        metrics = SessionMetrics()
        metrics.add_request(_record("r1"))
        metrics.add_request(_record("r2"))
        call = ToolCallRecord.of(
            "customer_orders",
            next(iter(ToolOutcome)),
            12,
        )
        metrics.add_tool_call(call)
        assert [request_record.request_id for request_record in metrics.request_log] == [
            "r1",
            "r2",
        ] and metrics.tool_calls == [call]

    def test_it_holds_nothing_else(self):
        metrics = SessionMetrics()
        with pytest.raises(InvalidValue, match="RequestRecords"):
            metrics.add_request({"model": "x"})
        with pytest.raises(InvalidValue, match="ToolCallRecords"):
            metrics.add_tool_call("customer_orders")

    def test_two_of_them_do_not_share_their_logs(self):
        first, second = SessionMetrics(), SessionMetrics()
        first.add_request(_record())
        assert second.request_log == [] and second.tool_calls == []
