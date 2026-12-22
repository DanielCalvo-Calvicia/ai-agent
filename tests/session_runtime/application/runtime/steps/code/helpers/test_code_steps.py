"""T-10.7: the table of the code steps and the contract with the declarations (`old/tests/test_phase_structure.py`, which checked the registry that is gone)."""
import json
import pathlib

import pytest

from session_runtime.application.runtime.steps.code.helpers.code_steps import build_code_step, code_step_names
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.step.step import Step
from tests.support.code_steps import Parts
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[7]
DECLARED = {path.stem: Step.from_dict(
    json.loads(path.read_text(encoding="utf-8")),
    path.stem,
) for path in sorted((RESOURCES_VIEW / "step_defs").glob("*.json"))}
CODE = {name: step for name, step in DECLARED.items() if step.kind.value == "code"}


def test_every_code_declaration_has_a_class_and_every_class_has_a_declaration():
    assert set(code_step_names()) == {step.function.value for step in CODE.values()} == {
        "action_executor",
        "tool_caller",
        "motion_validator",
        "gesture_builder",
    }


def test_a_code_step_is_built_from_its_declaration_and_is_a_function_of_the_state():
    parts = Parts()
    for name, step in CODE.items():
        assert callable(build_code_step(step, parts.context)), name


def test_a_function_that_is_not_a_code_step_is_refused_and_the_valid_ones_are_listed():
    import dataclasses
    step = dataclasses.replace(
        CODE["tool_caller"],
        function=type(CODE["tool_caller"].function)("nothing"),
    )
    with pytest.raises(ConfigError, match="'nothing' is not a code step.*action_executor"):
        build_code_step(
            step,
            Parts().context,
        )


def test_every_code_step_declares_a_function_with_its_own_name():
    assert all(step.function.value == name for name, step in CODE.items())


def test_the_context_is_all_a_code_step_needs():
    parts = Parts()
    for step in CODE.values():
        build_code_step(step, parts.context)
