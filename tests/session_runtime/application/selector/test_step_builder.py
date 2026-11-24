"""T-10.6: a domain Step turned into what a flow runs (the cases of `old/tests/test_step_declarations.py` about building a step)."""
import pytest

from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from tests.application.fakes import ScriptedLLM
from tests.application.engine.steps.helpers import builder, response, servers, step


def test_a_step_that_calls_a_model_is_a_runnable_step_with_the_rules_of_its_place():
    steps, _ = builder(ScriptedLLM())
    ref = StepRef.from_entry({
        "step": "project_manager",
        "pause_if": "needs_user_input",
        "retry_on_status": True,
    })
    runnable = steps.build(
        step("project_manager"),
        ref,
        servers(),
    )
    assert isinstance(
        runnable,
        RunnableStep,
    ) and runnable.name == "project_manager" and runnable.step_id == 2
    assert runnable.pause_if is PauseConditionName.NEEDS_USER_INPUT and runnable.retry_on_status is True


def test_the_place_without_rules_has_none():
    runnable = builder(ScriptedLLM())[0].build(
        step("draft_writer"),
        StepRef.from_entry("draft_writer"),
        servers(),
    )
    assert runnable.pause_if is None and runnable.retry_on_status is False


def _do_nothing(state):
    return None


def test_a_code_step_is_the_function_the_caller_gives_for_it():
    ran = []

    def remember_message(state):
        ran.append(state.message)

    steps, _ = builder(ScriptedLLM())
    runnable = steps.build(
        step("motion_validator"),
        StepRef.from_entry("motion_validator"),
        servers(),
        remember_message,
    )
    runnable.run(FlowState(message="m"))
    assert ran == ["m"] and runnable.step_id == 21


def test_a_code_step_with_no_function_is_a_mistake():
    with pytest.raises(ConfigError, match="plain code and no function was given"):
        builder(ScriptedLLM())[0].build(
            step("motion_validator"),
            StepRef.from_entry("motion_validator"),
            servers(),
        )


@pytest.mark.parametrize("name", ["cognitive_worker", "mcp_operator", "data_engineer"])
def test_a_step_run_once_per_action_cannot_be_a_position_of_a_flow(name):
    with pytest.raises(ConfigError, match="run once per action by the action executor"):
        builder(ScriptedLLM())[0].build(
            step(name),
            StepRef.from_entry(name),
            servers(),
        )


def test_a_function_the_declaration_names_that_does_not_exist_is_refused_when_the_step_is_built():
    from engine.domain.base_objects.step.step import Step
    import json
    from tests.application.engine.steps.helpers import ROOT
    declaration = json.loads((ROOT / "resources" / "step_defs" / "project_manager.json").read_text(encoding="utf-8"))
    declaration["functions"] = {"input": "does_not_exist"}
    with pytest.raises(ConfigError, match="does_not_exist"):
        builder(ScriptedLLM())[0].build(
            Step.from_dict(declaration, "project_manager"),
            StepRef.from_entry("project_manager"),
            servers(),
        )


def test_every_declared_step_that_is_not_per_action_builds():
    from tests.application.engine.steps.helpers import ROOT
    steps, _ = builder(ScriptedLLM())
    built = []
    for path in sorted((ROOT / "resources" / "step_defs").glob("*.json")):
        declared = step(path.stem)
        if declared.kind.value == "llm_per_action":
            continue
        if declared.kind.value == "code":
            code_function = _do_nothing
        else:
            code_function = None
        built.append(steps.build(
            declared,
            StepRef.from_entry(path.stem),
            servers(),
            code_function,
        ).name)
    assert len(built) == 13
