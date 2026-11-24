"""T-10.10: every profile of the repository runs end to end with a scripted model (the cases of `old/tests/test_profiles.py`, `test_profiles_mock.py`,
`test_plug_and_play.py`, `test_profile_own_steps.py` and `test_fast_triage_profile.py`)."""
import pytest

from tests.application.engine.flow.helpers import EDITED, SAFE, TOOL_PLAN, TRIAGE, goal, ok, orders_tools
from tests.application.engine.profile.helpers import ASSEMBLED, NO_ACTIONS, Harness, goal_and_category, motion

PLAIN_PLAN = [ok(**TRIAGE), ok(**NO_ACTIONS), ok(**SAFE), ok(**goal("draft")), ok(**EDITED)]
PLAIN_STEPS = [
    "triage_specialist",
    "project_manager",
    "safety_quality_gatekeeper",
    "draft_writer",
    "editor_in_chief",
]


def test_the_nine_real_profiles_are_there():
    assert sorted(ASSEMBLED.configuration.profiles) == [
        "chat",
        "default",
        "dynamics",
        "dynamics_fast",
        "dynamics_fast_triage",
        "gesture",
        "identification",
        "movement",
        "special",
    ]


@pytest.mark.parametrize("profile", ["default", "special", "dynamics"])
def test_the_profiles_of_the_special_flow_plan_check_write_and_edit(profile):
    harness = Harness(*PLAIN_PLAN)
    flow_result = harness.run(profile, "what is the stock of C1?")
    assert flow_result.reply == "The final answer." and flow_result.flow == "special" and harness.steps() == PLAIN_STEPS and harness.llm.script == []


def test_dynamics_calls_its_tool_in_code_and_default_has_no_tools():
    tools = orders_tools()
    plan = [ok(**TRIAGE), ok(**TOOL_PLAN), ok(**SAFE), ok(**goal("The order is 1.")), ok(**EDITED)]
    harness = Harness(*plan, tools=tools)
    assert harness.run(
        "dynamics",
        "the orders of C1",
    ).reply == "The final answer." and len(tools.calls) == 1
    # `default` has no tool: the planner is told no server and the tool is not called
    tools2 = orders_tools()
    harness2 = Harness(*plan, tools=tools2)
    import json
    harness2.run("default", "the orders of C1")
    assert json.loads(harness2.llm.requests[1].message.content.value)["available_mcp_servers"] == []


def test_identification_only_classifies():
    harness = Harness(ok(**TRIAGE))
    flow_result = harness.run("identification", "what is the stock of C1?")
    assert flow_result.reply == "" and flow_result.flow == "identification" and harness.steps() == ["triage_specialist"] and flow_result.state.user_goal is not None


def test_chat_writes_from_the_goal_and_the_category_an_earlier_profile_found():
    harness = Harness(
        ok(**goal("draft")),
        ok(**EDITED),
    )
    flow_result = harness.run(
        "chat",
        "hello",
        inputs=goal_and_category(),
    )
    assert flow_result.reply == "The final answer." and flow_result.flow == "conversation" and harness.steps() == [
        "draft_writer",
        "editor_in_chief",
    ]


def test_the_fast_profile_selects_calls_and_answers():
    tools = orders_tools()
    selection = dict(
        actions=TOOL_PLAN["actions"],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    harness = Harness(
        ok(**selection),
        ok(**goal("The order is 1.")),
        tools=tools,
    )
    flow_result = harness.run(
        "dynamics_fast",
        "the orders of C1",
        inputs=goal_and_category(),
    )
    assert flow_result.reply == "The order is 1." and flow_result.flow == "fast" and harness.steps() == [
        "tool_selector",
        "answer_writer",
    ] and len(tools.calls) == 1


def test_the_fast_profile_with_its_own_steps_does_its_own_triage():
    tools = orders_tools()
    selection = dict(
        actions=TOOL_PLAN["actions"],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    harness = Harness(
        ok(**TRIAGE),
        ok(**selection),
        ok(**goal("The order is 1.")),
        tools=tools,
    )
    flow_result = harness.run("dynamics_fast_triage", "the orders of C1")
    assert flow_result.reply == "The order is 1." and flow_result.flow == "dynamics_fast_triage" and harness.steps() == [
        "triage_specialist",
        "tool_selector",
        "answer_writer",
    ]


def test_movement_plans_and_validates():
    plan = {
        "is_motion_request": True,
        "spoken_reply": "Turning.",
        "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    flow_result = Harness(motion(plan)).run("movement", "move your left arm")
    assert flow_result.flow == "movement" and len(flow_result.movements) == 1 and flow_result.reply == "Turning."


def test_gesture_reads_the_emotion_and_builds_a_gesture_for_the_reply():
    flow_result = Harness(motion({
        "emotion": "joy",
        "intensity": 3,
        "improvised": [],
    })).run(
        "gesture",
        "I passed!",
        inputs={"reply": "Well done, congratulations!"},
    )
    assert flow_result.gesture is True and flow_result.movements and flow_result.reply == "" and flow_result.flow == "expression"


def test_every_call_is_recorded_with_the_profile_hash_of_the_assembly():
    harness = Harness(*PLAIN_PLAN)
    harness.run("special", "m")
    assert {request_record.profile_hash for request_record in harness.last_metrics.request_log} == {ASSEMBLED.hashes.hash_of("special")} and len(ASSEMBLED.hashes.hash_of("special")) == 64


def test_the_models_of_each_profile_are_the_ones_of_its_model_set():
    claude = Harness(
        ok(**goal("draft")),
        ok(**EDITED),
    )
    claude.run(
        "chat",
        "hello",
        inputs=goal_and_category(),
    )
    assert {request.model.id for request in claude.llm.requests} == {"claude-haiku-4-5"}
    proven = Harness(ok(**TRIAGE))
    proven.run("identification", "m")
    assert proven.llm.requests[0].model.id == "gemini-3.1-flash-lite"
