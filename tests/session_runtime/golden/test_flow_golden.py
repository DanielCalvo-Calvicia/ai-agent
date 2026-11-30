"""Characterization ("golden") test of the message flow of the NEW application (T-10.16).

A scripted model answers by response-format name and every call it gets is recorded; the sequence and the final reply are compared with `flow_golden.json`. The file was generated from the
new application after its diff against `old/tests/golden/flow_golden.json` was read by hand (the differences and why are in `docs/tasks/T-10_application-layer/T-10.16_golden-and-behaviour.md`
and `compare_with_old.py` lists them). A change to a prompt, schema, model or message format changes it on purpose:  UPDATE_GOLDEN=1 python -m pytest tests/session_runtime/golden
"""
import json
import os

import pytest

from tests.session_runtime.golden.golden_run import run_profile_scenario, run_scenario
from tests.session_runtime.golden.scenarios import PROFILE_SCENARIOS, SCENARIOS

GOLDEN_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "flow_golden.json",
)


def _load_golden():
    if not os.path.exists(GOLDEN_PATH):
        return {}
    with open(GOLDEN_PATH, "r", encoding="utf-8") as golden_file:
        return json.load(golden_file)


def _check(name, actual):
    if os.environ.get("UPDATE_GOLDEN") == "1":
        golden = _load_golden()
        golden[name] = actual
        with open(GOLDEN_PATH, "w", encoding="utf-8", newline="\n") as golden_file:
            json.dump(golden, golden_file, indent=2, sort_keys=True, ensure_ascii=False)
        return
    golden = _load_golden()
    assert name in golden, f"no golden data for {name}; run with UPDATE_GOLDEN=1 after reading the diff"
    assert actual["reply"] == golden[name]["reply"]
    assert [call["format"] for call in actual["calls"]] == [call["format"] for call in golden[name]["calls"]]
    assert actual["calls"] == golden[name]["calls"]
    assert actual["metrics"] == golden[name]["metrics"]


@pytest.mark.parametrize(
    "name",
    list(SCENARIOS),
)
def test_flow_matches_golden(name):
    _check(
        name,
        run_scenario(SCENARIOS[name]),
    )


@pytest.mark.parametrize(
    "name",
    list(PROFILE_SCENARIOS),
)
def test_profile_matches_golden(name):
    _check(
        name,
        run_profile_scenario(PROFILE_SCENARIOS[name]),
    )


def _same_request_whatever_the_model(call):
    return {key: field_value for key, field_value in call.items() if key != "model"}


# profile block -> (the scenario of the chain that has the same requests, the calls of it that belong to the profile)
CHAIN_OF_PROFILE = {
    "profile_identification": ("communication_goes_to_the_conversation_flow", slice(0, 1)),
    "profile_chat": ("communication_goes_to_the_conversation_flow", slice(1, None)),
    "profile_special": ("no_actions", slice(0, None)),
    "profile_movement": ("movement_goes_to_the_movement_flow_and_is_announced", slice(1, None)),
}


@pytest.mark.parametrize(
    "block",
    list(CHAIN_OF_PROFILE),
)
def test_the_requests_of_a_profile_are_the_requests_of_each_step_in_the_chain(block):
    golden = _load_golden()
    chain_name, part = CHAIN_OF_PROFILE[block]
    before = [_same_request_whatever_the_model(call) for call in golden[chain_name]["calls"][part]]
    now = [_same_request_whatever_the_model(call) for call in golden[block]["calls"]]
    assert now == before


def test_every_scenario_has_golden_data_and_nothing_else_is_in_the_file():
    assert set(_load_golden()) == set(SCENARIOS) | set(PROFILE_SCENARIOS)
