"""The script that lists the cases of the old tests and the new test that covers each (`old_inventory.py`, T-10.16)."""
import os

import pytest

from tests.session_runtime.golden import old_inventory as inventory


def test_the_words_of_a_case_leave_out_the_filler():
    assert inventory.words("test_a_failing_tool_is_tried_three_times") == {
        "failing",
        "tool",
        "tried",
        "three",
        "times",
    }


def test_the_cases_of_a_file_are_its_test_functions_and_methods_with_the_first_docstring(tmp_path):
    path = tmp_path / "test_x.py"
    path.write_text(
        'def helper():\n    pass\n\ndef test_one():\n    """Says one. More."""\n\nclass TestA:\n    def test_two(self):\n        pass\n',
        encoding="utf-8",
    )
    assert inventory.cases_of(str(path)) == [("test_one", "Says one. More."), ("test_two", "")]


def test_a_case_is_matched_to_the_new_test_that_shares_most_words():
    candidates = {
        "a.py::test_tool_is_retried_once": (inventory.words("test_tool_is_retried_once"), "x"),
        "b.py::test_other_thing": (inventory.words("test_other_thing"), "y"),
    }
    score, where = inventory.best_match(
        inventory.words("test_a_tool_is_retried_once_after_an_error"),
        candidates,
    )
    assert where == "a.py::test_tool_is_retried_once" and score > 0.4
    assert inventory.best_match(
        set(),
        candidates,
    ) == (0.0, "")


def test_the_new_tests_are_found_by_walking_the_tests_folder():
    found = inventory.new_cases()
    assert len(found) > 2000 and any(key.endswith("test_flow_matches_golden") for key in found)


@pytest.mark.skipif(
    not os.path.isdir(inventory.OLD_TESTS),
    reason="old/ is gone",
)
def test_the_script_reads_every_old_file_and_counts_the_cases(capsys):
    assert inventory.main([]) == 0
    assert "old cases" in capsys.readouterr().out
