"""T-10.9: the names only the application knows: the functions of the steps and the code steps (`TABLES` and the registry checks of the old assembly)."""
import dataclasses

from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.helpers.check_known_names import check_known_names
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.function_name import FunctionName
from engine.domain.base_objects.step.value_objects.step_functions import StepFunctions
from tests.application.engine.assembly.helpers import real_items


def _steps():
    return {name: Step.from_dict(
        declaration,
        name,
    ) for name, declaration in real_items()["step_defs"].items()}


def test_every_real_declaration_names_only_known_functions_and_code_steps():
    assert not check_known_names(
        _steps(),
        new_known_names(),
    ).has_problems


def test_a_function_of_an_llm_step_that_is_not_in_the_table_is_refused_with_the_valid_names():
    steps = _steps()
    steps["project_manager"] = dataclasses.replace(
        steps["project_manager"],
        functions=StepFunctions(input=FunctionName("planer_input")),
    )
    report = check_known_names(
        steps,
        new_known_names(),
    )
    (message,) = report.all_problems()
    assert message.startswith("functions.input: 'planer_input' is not a function") and "planner_input" in message
    assert list(report.problems)[0].value == "step_defs/project_manager"


def test_a_name_in_the_wrong_slot_is_refused():
    steps = _steps()
    steps["draft_writer"] = dataclasses.replace(
        steps["draft_writer"],
        functions=StepFunctions(apply=FunctionName("planner_input")),
    )
    assert check_known_names(
        steps,
        new_known_names(),
    ).has_problems


def test_a_code_step_that_names_a_function_that_does_not_exist_is_refused_with_the_valid_names():
    steps = _steps()
    steps["motion_validator"] = dataclasses.replace(
        steps["motion_validator"],
        function=FunctionName("motion_checker"),
    )
    (message,) = check_known_names(
        steps,
        new_known_names(),
    ).all_problems()
    assert "'motion_checker' is not a code step" in message and "motion_validator" in message
