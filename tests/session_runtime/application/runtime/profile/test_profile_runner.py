"""T-10.10: one profile for one message: the state it starts with, the waiting run it resumes, the errors (the cases of `old/tests/test_profile_api.py` about the runner)."""
import pytest

from engine.domain.base_objects.agent_configuration.errors.unknown_profile import UnknownProfile
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.llm.request.message import Message
from engine.domain.base_objects.profile.errors.profile_mismatch import ProfileMismatch
from tests.application.fakes import FakeSettings
from tests.application.engine.flow.helpers import ASK, EDITED, SAFE, TRIAGE, goal, ok, text, verdict
from tests.application.engine.profile.helpers import NO_ACTIONS, Harness, goal_and_category, motion

ASKING = [ok(**{**TRIAGE, **ASK}), text("Which customer do you mean?")]


def test_an_unknown_or_disabled_profile_is_refused():
    with pytest.raises(UnknownProfile):
        Harness().run("nobody")


def test_the_history_reaches_the_first_step():
    harness = Harness(ok(**TRIAGE))
    harness.run(
        "identification",
        "and C2?",
        history=[Message.of("user", "stock of C1?"), Message.of("assistant", "It is 4.")],
    )
    told = harness.llm.requests[0].message.content.value
    assert told.startswith("Conversation so far:\nuser: stock of C1?\nassistant: It is 4.") and told.endswith("Current user message:\nand C2?")


def test_a_run_that_asks_the_user_is_resumed_by_the_next_message_of_the_same_profile():
    harness = Harness(
        *ASKING,
        verdict("answered", "customer C1"),
        ok(**TRIAGE),
        ok(**NO_ACTIONS),
        ok(**SAFE),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    first = harness.run("special", "what are the orders?")
    assert first.paused is not None and first.paused.kind is PauseKind.INPUT and first.reply == "Which customer do you mean?"
    second = harness.run("special", "C1", paused=first.paused)
    assert second.reply == "The final answer." and second.paused is None and harness.llm.script == []


def test_a_profile_that_runs_the_same_flow_may_take_the_answer():
    harness = Harness(
        *ASKING,
        verdict("answered", "customer C1"),
        ok(**TRIAGE),
        ok(**NO_ACTIONS),
        ok(**SAFE),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    first = harness.run("dynamics", "what are the orders?")
    assert harness.run("default", "C1", paused=first.paused).reply == "The final answer."


def test_a_profile_that_runs_another_flow_cannot_take_the_answer_and_the_run_stays_as_it_was():
    harness = Harness(*ASKING)
    first = harness.run("special", "what are the orders?")
    before = len(harness.llm.requests)
    with pytest.raises(ProfileMismatch, match="flow 'special', not to profile 'identification'"):
        harness.run("identification", "C1", paused=first.paused)
    assert len(harness.llm.requests) == before and first.paused.state.answers == []


def test_two_messages_never_share_a_state():
    harness = Harness(
        ok(**TRIAGE),
        ok(**TRIAGE),
    )
    first, second = harness.run("identification", "one"), harness.run("identification", "two")
    assert first.state is not second.state and first.state.message == "one" and second.state.message == "two"


# ---- the movement setting of the client ---------------------------------------------------------------------------------------------------

MOVE = {
    "is_motion_request": True,
    "spoken_reply": "Turning.",
    "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
    "next_step": {"status": "proceed"},
}


def test_a_new_movement_run_gets_the_setting_of_this_message():
    for speak, reply in ((True, "Turning."), (False, "")):
        flow_result = Harness(motion(MOVE)).run("movement", "move", speak_movements=speak)
        assert isinstance(
            flow_result.state,
            MotionFlowState,
        ) and flow_result.state.speak_movements is speak and flow_result.reply == reply and len(flow_result.movements) == 1


def test_a_resumed_movement_run_gets_the_setting_of_the_message_that_resumes_it_not_of_the_one_that_paused():
    ask = {
        "is_motion_request": True,
        "spoken_reply": "",
        "movements": [],
        "next_step": {"status": "awaiting_user_input", "requested_user_input": ["which arm"]},
    }
    harness = Harness(
        motion(ask),
        text("Which arm?"),
        verdict("answered", "the left"),
        motion(MOVE),
    )
    first = harness.run("movement", "move", speak_movements=True)
    assert first.paused is not None and first.paused.state.speak_movements is True
    second = harness.run("movement", "the left", paused=first.paused, speak_movements=False)
    assert second.reply == "" and len(second.movements) == 1 and second.state.speak_movements is False


# ---- inputs and the initial state ----------------------------------------------------------------------------------------------------------

def test_the_inputs_fill_the_state_and_the_profile_does_not_triage_again():
    harness = Harness(
        ok(**goal("draft")),
        ok(**EDITED),
    )
    values = goal_and_category()
    flow_result = harness.run("chat", "hello", inputs=values)
    assert flow_result.state.task_category is values["task_category"] and flow_result.state.user_goal.summary.value == "s" and "triage_specialist" not in harness.steps()


def test_the_speech_length_of_a_gesture_is_worked_out_from_the_reply_with_the_rate_of_the_settings():
    harness = Harness(
        motion({"emotion": "calm", "intensity": 2, "improvised": []}),
        settings=FakeSettings({
            "AI_AGENT_RETRY_WAIT_SECONDS": "0",
            "AI_AGENT_SPEECH_CHARS_PER_SECOND": "10",
        }),
    )
    flow_result = harness.run("gesture", "m", inputs={"reply": "x" * 50})
    assert isinstance(
        flow_result.state,
        ExpressionFlowState,
    ) and flow_result.state.speech_seconds == 5.0 and flow_result.state.reply == "x" * 50


def test_a_speech_length_the_client_sent_is_kept():
    flow_result = Harness(motion({
        "emotion": "calm",
        "intensity": 2,
        "improvised": [],
    })).run(
        "gesture",
        "m",
        inputs={"reply": "x" * 50, "speech_seconds": 2.5},
    )
    assert flow_result.state.speech_seconds == 2.5


def test_the_default_rate_is_fourteen_characters_a_second():
    flow_result = Harness(motion({
        "emotion": "calm",
        "intensity": 2,
        "improvised": [],
    })).run(
        "gesture",
        "m",
        inputs={"reply": "x" * 28},
    )
    assert flow_result.state.speech_seconds == 2.0
