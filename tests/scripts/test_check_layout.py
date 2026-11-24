"""`scripts/check_layout.py` (T-12.3): it prints the plan of the three-module layout, writes `old-to-new.md` and fails when the plan is broken.

The tests on the real files are skipped once `domain/`, `application/` and `infrastructure/` are gone (T-12.8): after that the command reads the real tree.
"""
import pytest

from scripts import check_layout
from scripts import layout_steps
from tests.architecture.layout_rules import (
    HARD,
    KNOWN_HARD_IMPORTS,
    LEGACY_FOLDERS,
    PROJECT_ROOT,
    plan_findings,
)

THE_OLD_FOLDERS_EXIST = any((PROJECT_ROOT / folder).is_dir() for folder in LEGACY_FOLDERS)
THE_OLD_FOLDERS_ARE_THERE = pytest.mark.skipif(
    not THE_OLD_FOLDERS_EXIST,
    reason="the old folders are gone: the command reads the real tree now",
)

PLANNED_FILES_PER_STEP = {
    "T-12.4": 117,
    "T-12.5": 97,
    "T-12.6": 30,
    "T-12.7": 55,
    "T-12.8": 40,
}


@pytest.fixture(scope="module")
def plan():
    return plan_findings()


@THE_OLD_FOLDERS_ARE_THERE
def test_the_files_each_step_moves_are_the_ones_the_tasks_promise(plan):
    places, uncovered, shared, findings = plan
    assert check_layout.counts_per_step(places) == PLANNED_FILES_PER_STEP


@THE_OLD_FOLDERS_ARE_THERE
def test_the_counts_per_module_and_layer_add_up_to_the_files_that_move(plan):
    places, uncovered, shared, findings = plan
    counts = check_layout.counts_per_layer(places)
    assert sum(counts.values()) == sum(PLANNED_FILES_PER_STEP.values())
    assert counts["engine/domain"] == 117
    assert counts["session_runtime/domain"] == 97
    assert counts["engine/application"] == 30
    assert counts["session_runtime/application"] == 55
    assert counts["engine/infrastructure"] == 34


@THE_OLD_FOLDERS_ARE_THERE
def test_the_table_has_one_row_per_file_and_agrees_with_the_one_in_the_task_folder(plan):
    places, uncovered, shared, findings = plan
    rows = check_layout.table_rows(places)
    assert len(rows) == 339
    written = check_layout.TABLE_PATH
    with open(written, encoding="utf-8") as table_file:
        written_rows = [line for line in table_file.read().split("\n") if line.startswith("| `")]
    assert rows == written_rows


@THE_OLD_FOLDERS_ARE_THERE
def test_the_report_names_the_hard_imports_and_the_imports_to_rewire(plan):
    places, uncovered, shared, findings = plan
    lines = check_layout.report_lines(places, uncovered, shared, findings)
    text = "\n".join(lines)
    assert "files that move (without __init__.py): 339" in text
    assert "hard imports: 4" in text
    assert "imports to rewire through a door: 80 in 32 files" in text
    assert "files no rule covers: 0" in text
    assert "files that would share a place: 0" in text


@THE_OLD_FOLDERS_ARE_THERE
def test_the_command_succeeds_while_the_hard_imports_are_the_expected_ones(plan):
    places, uncovered, shared, findings = plan
    assert check_layout.exit_code(uncovered, shared, findings, old_folders_exist=True) == 0


def test_a_file_no_rule_covers_makes_the_command_fail():
    assert check_layout.exit_code(
        ["nowhere/else.py"],
        {},
        set(),
        old_folders_exist=True,
    ) == 1


def test_an_init_file_no_rule_covers_does_not_make_the_command_fail():
    findings = {(HARD, "x", source, destination) for source, destination in KNOWN_HARD_IMPORTS}
    assert check_layout.exit_code(
        ["application/__init__.py"],
        {},
        findings,
        old_folders_exist=True,
    ) == 0


def test_two_files_that_share_a_place_make_the_command_fail():
    assert check_layout.exit_code(
        [],
        {"engine/x.py": ["a.py", "b.py"]},
        set(),
        old_folders_exist=True,
    ) == 1


def test_a_hard_import_that_is_not_expected_makes_the_command_fail():
    findings = {(HARD, "engine imports session_runtime", "engine/a.py", "session_runtime/b.py")}
    assert check_layout.exit_code([], {}, findings, old_folders_exist=True) == 1


def test_once_the_old_folders_are_gone_any_hard_import_makes_the_command_fail():
    findings = {(HARD, "engine imports session_runtime", "engine/a.py", "session_runtime/b.py")}
    assert check_layout.exit_code([], {}, findings, old_folders_exist=False) == 1
    assert check_layout.exit_code(
        [],
        {},
        set(),
        old_folders_exist=False,
    ) == 0


def test_every_step_of_the_move_has_a_prefix_and_the_resource_step_is_the_last():
    assert list(layout_steps.SOURCE_STEPS) == ["T-12.4", "T-12.5", "T-12.6", "T-12.7", "T-12.8"]
    assert layout_steps.ALL_STEPS[-1] == layout_steps.RESOURCE_STEP


def test_a_new_path_belongs_to_the_step_whose_prefix_it_starts_with():
    assert layout_steps.step_of("engine/domain/base_objects/step/step.py") == "T-12.4"
    assert layout_steps.step_of("session_runtime/application/selector/profile_gate.py") == "T-12.7"
    assert layout_steps.step_of("client_connection/application/mappers/outbound/message_answer.py") == "T-12.8"
    assert layout_steps.step_of("somewhere/else.py") is None
