"""T-10.6: the table the assembly checks the names of the declarations against (the cases of `old/tests/test_step_declarations.py` about the functions)."""
import json
import pathlib

import pytest

from session_runtime.application.runtime.steps.helpers.named_functions import FUNCTION_TABLES, named_function, named_function_names
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[6]
DECLARATIONS = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted((RESOURCES_VIEW / "step_defs").glob("*.json"))}


def test_the_names_of_each_slot():
    assert set(named_function_names("input")) == {
        "message_with_history",
        "planner_input",
        "safety_input",
        "exchange_text",
        "selector_input",
    }
    assert set(named_function_names("apply")) == {
        "load_from_response",
        "motion_plan_result",
        "emotion_result",
    }
    assert set(named_function_names("extra")) == {"worker_extra", "operator_extra"}


def test_every_function_a_real_declaration_names_exists():
    named = []
    for declaration in DECLARATIONS.values():
        for slot, name in (declaration.get("functions") or {}).items():
            named.append((slot, name))
    assert len(named) == 11
    for slot, name in named:
        assert callable(named_function(slot, name)), (slot, name)


def test_every_function_of_the_table_is_used_by_a_real_declaration_so_none_is_dead_code():
    used = set()
    for declaration in DECLARATIONS.values():
        for slot, name in (declaration.get("functions") or {}).items():
            used.add((slot, name))
    in_the_tables = set()
    for slot in FUNCTION_TABLES:
        for name in named_function_names(slot):
            in_the_tables.add((slot, name))
    assert in_the_tables == used


def test_a_name_that_is_not_in_the_table_is_refused_and_the_valid_ones_are_listed():
    with pytest.raises(
        ConfigError,
        match="functions.input: 'nothing' is not a function.*message_with_history",
    ):
        named_function("input", "nothing")


def test_a_slot_that_does_not_exist_is_refused():
    with pytest.raises(ConfigError, match="unknown key 'output'"):
        named_function("output", "x")


def test_a_name_is_looked_up_in_its_own_slot_only():
    with pytest.raises(ConfigError):
        named_function("apply", "planner_input")
