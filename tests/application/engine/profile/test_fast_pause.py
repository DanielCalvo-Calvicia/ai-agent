"""The fast flow and the profile with its own steps pause to ask for a missing value and resume with the answer (the cases of the old `test_fast_flow.py` and `test_fast_triage_profile.py`; T-10.16)."""
from tests.application.engine.flow.helpers import ASK, TOOL_PLAN, TRIAGE, goal, ok, text, verdict, orders_tools
from tests.application.engine.profile.helpers import Harness, goal_and_category

SELECTION = dict(
    actions=TOOL_PLAN["actions"],
    next_step={"status": "proceed", "ready_to_execute": True},
)
SELECTOR_ASKS = dict(actions=[], next_step=ASK["next_step"])


def test_a_missing_value_pauses_the_fast_flow_before_any_tool_call_and_the_answer_resumes_it():
    tools = orders_tools()
    harness = Harness(
        ok(**SELECTOR_ASKS),
        text("Which customer do you mean?"),
        verdict("answered", "customer C1"),
        ok(**SELECTION),
        ok(**goal("The order is 1.")),
        tools=tools,
    )
    first = harness.run(
        "dynamics_fast",
        "the orders",
        inputs=goal_and_category(),
    )
    assert first.paused is not None and first.reply == "Which customer do you mean?" and tools.calls == [] and first.flow == "fast"
    second = harness.run("dynamics_fast", "C1", paused=first.paused)
    assert second.paused is None and second.reply == "The order is 1." and len(tools.calls) == 1
    assert harness.steps() == [
        "answer_checker",
        "tool_selector",
        "answer_writer",
    ]               # the answer is checked, the step that asked runs again with it, then the writer


def test_a_missing_value_pauses_the_profile_with_its_own_steps_at_the_triage_and_the_answer_resumes_it():
    tools = orders_tools()
    asking = {**TRIAGE, **ASK}
    harness = Harness(
        ok(**asking),
        text("What do you want me to do?"),
        verdict("answered", "the orders of C1"),
        ok(**TRIAGE),
        ok(**SELECTION),
        ok(**goal("The order is 1.")),
        tools=tools,
    )
    first = harness.run("dynamics_fast_triage", "do the thing")
    assert first.paused is not None and tools.calls == [] and harness.steps() == [
        "triage_specialist",
        "user_clarification",
    ] and first.flow == "dynamics_fast_triage"
    second = harness.run("dynamics_fast_triage", "the orders of C1", paused=first.paused)
    assert second.paused is None and second.reply == "The order is 1." and len(tools.calls) == 1
    assert harness.steps() == [
        "answer_checker",
        "triage_specialist",
        "tool_selector",
        "answer_writer",
    ]            # the selector did not run before the answer


def test_only_the_same_profile_can_resume_the_run_of_a_profile_with_its_own_steps():
    import pytest
    from engine.domain.base_objects.profile.errors.profile_mismatch import ProfileMismatch
    harness = Harness(
        ok(**{**TRIAGE, **ASK}),
        text("What do you want me to do?"),
    )
    first = harness.run("dynamics_fast_triage", "do the thing")
    with pytest.raises(ProfileMismatch):
        harness.run("special", "the orders of C1", paused=first.paused)
