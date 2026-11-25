"""T-12.11: the names a declaration may use that only the runtime can run, given to the assembly instead of imported by it."""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.known_names import FUNCTION_SLOTS, KnownNames


def test_it_keeps_the_code_steps_and_the_functions_of_each_slot():
    known = KnownNames(
        code_steps=("tool_caller", "motion_validator"),
        functions={"input": ["planner_input"], "apply": ("plain_apply",)},
    )
    assert known.code_steps == ("tool_caller", "motion_validator")
    assert known.functions_of("input") == ("planner_input",)
    assert known.functions_of("apply") == ("plain_apply",)


def test_a_slot_it_was_not_given_has_no_functions():
    assert KnownNames().functions_of("extra") == ()
    assert KnownNames().code_steps == ()


def test_the_slots_are_the_three_a_step_declaration_has():
    assert FUNCTION_SLOTS == ("input", "apply", "extra")


def test_it_does_not_share_its_tables_with_the_caller():
    names = ["planner_input"]
    functions = {"input": names}
    known = KnownNames(functions=functions)
    names.append("invented")
    functions["extra"] = ["invented"]
    assert known.functions_of("input") == ("planner_input",) and known.functions_of("extra") == ()


@pytest.mark.parametrize(
    "arguments",
    [
        {"code_steps": "tool_caller"},
        {"code_steps": (" ",)},
        {"code_steps": (3,)},
        {"functions": {"output": ("x",)}},
        {"functions": {"input": "planner_input"}},
        {"functions": {"input": ("",)}},
        {"functions": ["input"]},
    ],
)
def test_what_is_not_a_list_of_names_is_refused(arguments):
    with pytest.raises(InvalidValue):
        KnownNames(**arguments)
