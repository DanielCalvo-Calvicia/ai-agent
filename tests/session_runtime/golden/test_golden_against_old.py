"""The golden file of the new application against the one of the old (`old/tests/golden/flow_golden.json`, read as DATA): every difference is one of the two kinds the layout allows
(T-10.16). Skipped when `old/` is gone (T-10.19 deletes it, last)."""
import os

import pytest

from tests.session_runtime.golden import compare_with_old as compare

OLD_EXISTS = os.path.exists(compare.OLD)


def test_the_text_the_old_file_kept_is_read_back_as_plain_data():
    text = ("{'user_goal': UserGoal(summary=Summary(value='s'), expected_outcome=ExpectedOutcome(value='o')), 'task_category': TaskCategory(domain=Domain(value=<Domains.SYSTEM: 'system'>), "
            "type=Type(value=<Types.ANALYSIS: 'analysis'>), complexity=Complexity(value=<Complexities.LOW: 'low'>)), 'x': None, 'y': []}")
    assert compare.old_message(text) == {
        "user_goal": {"summary": "s", "expected_outcome": "o"},
        "task_category": {"domain": "system", "type": "analysis", "complexity": "low"},
    }


def test_a_value_that_is_empty_says_nothing_so_the_old_none_and_the_new_empty_text_are_the_same():
    assert compare.same_content(
        "{'a': Id(value='x'), 'b': None, 'c': None}",
        '{"a": "x", "b": "", "c": []}',
    )
    assert not compare.same_content("{'a': Id(value='x')}", '{"a": "y"}')


def test_the_subactions_the_old_text_kept_by_id_are_the_array_of_the_new():
    old = "{'subactions': {'1.1': {'id': '1.1'}, '1.2': {'id': '1.2'}}}"
    assert compare.same_content(
        old,
        '{"subactions": [{"id": "1.1"}, {"id": "1.2"}]}',
    ) and not compare.same_content(
        old,
        '{"subactions": [{"id": "1.2"}, {"id": "1.1"}]}',
    )


def test_the_intent_the_old_file_kept_as_a_repr_is_read_as_the_new_dictionary():
    assert compare.old_intent("Intent(primary='decision_support', secondary=('a', 'b'), confidence=0.9)") == {
        "primary": "decision_support",
        "secondary": ["a", "b"],
        "confidence": 0.9,
    }
    assert compare.old_intent("Intent(primary='x', secondary=(), confidence=1.0)")["secondary"] == []


def test_a_difference_in_a_reply_a_call_a_model_a_prompt_or_the_metrics_is_found():
    base = {"s": {
        "reply": "r",
        "calls": [{
            "format": "f",
            "model": "m",
            "system_prompt_sha": "a",
            "system_prompt_len": 1,
            "schema_sha": "b",
            "temperature": 1.0,
            "top_p": None,
            "max_tokens": 1,
            "seed": None,
            "reasoning": "None",
            "intent": "Intent(primary='x', secondary=(), confidence=1.0)",
            "tools": "[]",
            "user_message": "{}",
        }],
        "metrics": {"total_requests": 1},
    }}
    new = {"s": {
        **base["s"],
        "calls": [{
            **base["s"]["calls"][0],
            "intent": {"primary": "x", "secondary": [], "confidence": 1.0},
            "user_message": "{}",
        }],
    }}
    assert compare.compare(base, new) == []
    for field, changed_value in (
        ("model", "other"),
        ("system_prompt_sha", "z"),
        ("schema_sha", "z"),
        ("temperature", 0.2),
    ):
        changed = {"s": {**new["s"], "calls": [{**new["s"]["calls"][0], field: changed_value}]}}
        assert any(field in line for line in compare.compare(base, changed)), field
    assert any("REPLY" in line for line in compare.compare(base, {"s": {**new["s"], "reply": "x"}}))
    assert any("CALLS" in line for line in compare.compare(base, {"s": {**new["s"], "calls": []}}))
    assert any("METRICS" in line for line in compare.compare(
        base,
        {"s": {**new["s"], "metrics": {"total_requests": 2}}},
    ))
    assert any("only in" in line for line in compare.compare(base, {}))


@pytest.mark.skipif(
    not OLD_EXISTS,
    reason="old/ is gone: the comparison was read and written in the notes of T-10.16",
)
def test_the_new_golden_file_differs_from_the_old_only_in_the_wording_of_the_messages_and_the_tools_of_the_operator():
    differences = compare.compare(
        compare._load(compare.OLD),
        compare._load(compare.NEW),
    )
    unexplained = []
    tools_lines = []
    wording_lines = []
    for line in differences:
        if "WORDING" in line:
            wording_lines.append(line)
        if "TOOLS" in line:
            tools_lines.append(line)
        if "WORDING" not in line and "TOOLS" not in line:
            unexplained.append(line)
    assert unexplained == [], "\n".join(unexplained)
    assert all("phase5_single_action_response_format" in line for line in tools_lines)
    # the messages of every step are written from to_dict()
    assert len(wording_lines) >= 50


@pytest.mark.skipif(not OLD_EXISTS, reason="old/ is gone")
def test_every_scenario_of_the_old_file_is_in_the_new_one():
    assert set(compare._load(compare.OLD)) == set(compare._load(compare.NEW))
