"""`scripts/move_layout.py` and `scripts/layout_steps.py` (T-12.3): a step moves the files of the plan and rewrites every import, and nothing else.

The tests that move files work on a small project built in `tmp_path` (no git: the files are renamed); the tests that read the plan work on the real files and are skipped
once `domain/`, `application/` and `infrastructure/` are gone, because then there is nothing left to plan.
"""
import os

import pytest

from scripts import layout_steps
from scripts import move_layout
from tests.architecture.layout_rules import LEGACY_FOLDERS, PROJECT_ROOT, load_python_files, plan_of

THE_OLD_FOLDERS_EXIST = any((PROJECT_ROOT / folder).is_dir() for folder in LEGACY_FOLDERS)


def _write(root, relative, text=""):
    full = root / relative
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(text, encoding="utf-8")


def _small_project(root):
    for folder in (
        "domain",
        "domain/base_objects",
        "domain/base_objects/user",
        "domain/base_objects/step",
        "application",
        "application/ports",
        "application/ports/outbound",
        "application/engine",
        "application/engine/session",
        "tests/domain/user",
        "tests/domain/step",
    ):
        _write(root, folder + "/__init__.py")
    _write(root, "domain/base_objects/user/user.py", "class User:\n    pass\n")
    _write(root, "domain/base_objects/step/step.py", "class Step:\n    pass\n")
    _write(root, "application/ports/outbound/clock_port.py", "class ClockPort:\n    pass\n")
    _write(
        root,
        "application/engine/session/session_service.py",
        "from domain.base_objects.user.user import User\n"
        "from application.ports.outbound import clock_port\n"
        "from application.ports.outbound.clock_port import ClockPort\n"
        "SOURCE = 'domain/base_objects/user/user.py'\n"
        "PATCH = 'application.engine.session.session_service.User'\n",
    )
    _write(
        root,
        "tests/domain/user/test_user.py",
        "from domain.base_objects.user.user import User\n",
    )
    _write(
        root,
        "tests/domain/step/test_step.py",
        "from domain.base_objects.step.step import Step\n",
    )
    _write(root, "README.md", "The user is in `domain/base_objects/user/user.py`.\n")


def _read(root, relative):
    return (root / relative).read_text(encoding="utf-8")


def test_a_dry_run_writes_nothing(tmp_path):
    _small_project(tmp_path)
    before = _read(tmp_path, "application/engine/session/session_service.py")
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=False,
    )
    assert report["applied"] is False
    assert report["moves"]
    assert (tmp_path / "domain/base_objects/user/user.py").is_file()
    assert _read(tmp_path, "application/engine/session/session_service.py") == before
    assert "application/engine/session/session_service.py" in report["rewritten"]


def test_a_step_moves_the_files_of_its_plan_and_leaves_the_others(tmp_path):
    _small_project(tmp_path)
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=True,
    )
    assert report["applied"] is True
    new_user = "session_runtime/domain/base_objects/session_objects/user/user.py"
    assert (tmp_path / new_user).is_file()
    assert not (tmp_path / "domain/base_objects/user/user.py").exists()
    assert (tmp_path / "domain/base_objects/step/step.py").is_file()


def test_the_imports_the_names_and_the_paths_are_rewritten(tmp_path):
    _small_project(tmp_path)
    move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=True,
    )
    text = _read(tmp_path, "application/engine/session/session_service.py")
    assert "from session_runtime.domain.base_objects.session_objects.user.user import User" in text
    assert "SOURCE = 'session_runtime/domain/base_objects/session_objects/user/user.py'" in text
    assert "from application.ports.outbound import clock_port" in text
    readme = _read(tmp_path, "README.md")
    assert "`session_runtime/domain/base_objects/session_objects/user/user.py`" in readme


def test_a_package_style_import_of_a_moved_module_follows_the_module(tmp_path):
    _small_project(tmp_path)
    move_layout.apply_step(
        str(tmp_path),
        "T-12.6",
        apply=True,
    )
    text = _read(tmp_path, "application/engine/session/session_service.py")
    assert "from engine.application.ports.outbound import clock_port" in text
    assert "from engine.application.ports.outbound.clock_port import ClockPort" in text


def test_the_test_of_a_moved_file_moves_beside_it(tmp_path):
    _small_project(tmp_path)
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=True,
    )
    moved_test = "tests/session_runtime/domain/base_objects/session_objects/user/test_user.py"
    assert (tmp_path / moved_test).is_file()
    assert not (tmp_path / "tests/domain/user/test_user.py").exists()
    assert (tmp_path / "tests/domain/step/test_step.py").is_file()
    assert "from session_runtime.domain.base_objects.session_objects.user.user import User" in _read(
        tmp_path,
        moved_test,
    )
    assert report["test_moves"]


def test_every_new_folder_gets_an_init_file_and_an_emptied_old_folder_is_removed(tmp_path):
    _small_project(tmp_path)
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=True,
    )
    for folder in (
        "session_runtime",
        "session_runtime/domain",
        "session_runtime/domain/base_objects",
        "session_runtime/domain/base_objects/session_objects",
        "session_runtime/domain/base_objects/session_objects/user",
    ):
        assert (tmp_path / folder / "__init__.py").is_file(), folder
    assert not (tmp_path / "domain/base_objects/user").exists()
    assert (tmp_path / "domain/base_objects/step").is_dir()
    assert "domain/base_objects/user" in report["removed_folders"]


def test_a_step_that_finds_an_existing_target_refuses_and_changes_nothing(tmp_path):
    _small_project(tmp_path)
    _write(tmp_path, "session_runtime/domain/base_objects/session_objects/user/user.py", "x = 1\n")
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.5",
        apply=True,
    )
    assert report["applied"] is False
    assert any("the target exists" in problem for problem in report["problems"])
    assert (tmp_path / "domain/base_objects/user/user.py").is_file()


def test_a_missing_source_is_refused():
    problems = move_layout.refusals(
        str(PROJECT_ROOT),
        [("nowhere/at_all.py", "engine/x.py")],
    )
    assert problems == ["the source is missing: nowhere/at_all.py"]


def test_a_name_is_not_rewritten_inside_a_longer_name():
    pattern = move_layout.name_pattern(["application.engine.flow"])
    new_text = pattern.sub(
        move_layout.replacement_for({"application.engine.flow": "x.flow"}),
        "import application.engine.flow\nimport application.engine.flow_extra\nimport my.application.engine.flow\n",
    )
    assert new_text == "import x.flow\nimport application.engine.flow_extra\nimport my.application.engine.flow\n"


def test_a_package_import_that_names_modules_of_two_new_places_is_split():
    modules = {
        "application.engine.profile.profile_gate": "session_runtime.application.selector.profile_gate",
        "application.engine.profile.profile_runner": "session_runtime.application.runtime.profile.profile_runner",
    }
    text = "from application.engine.profile import profile_gate, profile_runner as runner\n"
    new_text, unresolved = move_layout.rewrite_package_imports(text, modules)
    assert new_text == (
        "from session_runtime.application.selector import profile_gate\n"
        "from session_runtime.application.runtime.profile import profile_runner as runner\n"
    )
    assert unresolved == []


def test_a_parenthesised_import_of_a_moved_module_is_reported_for_a_hand():
    modules = {"application.engine.profile.profile_gate": "session_runtime.application.selector.profile_gate"}
    text = "from application.engine.profile import (\n    profile_gate,\n)\n"
    new_text, unresolved = move_layout.rewrite_package_imports(text, modules)
    assert new_text == text
    assert unresolved == ["from application.engine.profile import ("]


def test_a_file_that_does_not_compile_after_the_rewrite_is_reported(tmp_path):
    _write(tmp_path, "broken.py", "def (:\n")
    errors = move_layout.compile_files(
        str(tmp_path),
        ["broken.py"],
    )
    assert len(errors) == 1
    assert errors[0].startswith("broken.py")


def test_the_data_folders_move_into_resources(tmp_path):
    for folder in layout_steps.RESOURCE_FOLDERS:
        _write(tmp_path, folder + "/one.json", "{}")
    report = move_layout.apply_step(
        str(tmp_path),
        layout_steps.RESOURCE_STEP,
        apply=True,
    )
    assert report["applied"] is True
    for folder in layout_steps.RESOURCE_FOLDERS:
        assert (tmp_path / "resources" / folder / "one.json").is_file()
        assert not (tmp_path / folder).exists()


def test_an_unknown_step_is_refused_by_the_command(capsys):
    assert move_layout.main(["--step", "T-12.99"]) == 2
    assert "unknown step" in capsys.readouterr().out


@pytest.mark.skipif(
    not THE_OLD_FOLDERS_EXIST,
    reason="the old folders are gone: there is nothing left to plan",
)
def test_the_dry_run_of_each_step_lists_only_the_files_of_that_step():
    for step, prefixes in layout_steps.SOURCE_STEPS.items():
        report = move_layout.apply_step(
            str(PROJECT_ROOT),
            step,
            apply=False,
        )
        assert report["problems"] == [], step
        for old_path, new_path in report["moves"]:
            assert new_path.startswith(prefixes), (step, old_path, new_path)
        for old_path, new_path in report["test_moves"]:
            assert new_path.startswith("tests/" + prefixes[0].split("/")[0]) or new_path.startswith("tests/client_connection"), (
                step,
                new_path,
            )


@pytest.mark.skipif(
    not THE_OLD_FOLDERS_EXIST,
    reason="the old folders are gone: there is nothing left to plan",
)
def test_the_steps_together_move_every_file_of_the_plan_once():
    old_files = load_python_files(LEGACY_FOLDERS, PROJECT_ROOT)
    places, uncovered, shared = plan_of(list(old_files))
    moved = []
    for step in layout_steps.SOURCE_STEPS:
        for old_path, new_path in layout_steps.moves_of_step(places, step):
            moved.append(old_path)
    assert sorted(moved) == sorted(places)
    assert len(moved) == len(set(moved))


@pytest.mark.skipif(
    not THE_OLD_FOLDERS_EXIST,
    reason="the old folders are gone: there is nothing left to plan",
)
def test_the_dry_run_of_the_resource_step_moves_the_eight_folders_and_nothing_else():
    report = move_layout.apply_step(
        str(PROJECT_ROOT),
        layout_steps.RESOURCE_STEP,
        apply=False,
    )
    assert report["problems"] == []
    assert report["moves"]
    for old_path, new_path in report["moves"]:
        assert new_path == "resources/" + old_path
        assert old_path.split("/")[0] in layout_steps.RESOURCE_FOLDERS
    assert not os.path.exists(PROJECT_ROOT / "resources" / "profiles" / "default.json")


def test_a_package_name_does_not_eat_the_start_of_a_longer_module_name():
    pattern = move_layout.name_pattern(
        [],
        ["domain.base_objects.llm"],
    )
    names = {"domain.base_objects.llm": "engine.domain.base_objects.llm"}
    replacement = move_layout.replacement_for(names)
    text = "import domain.base_objects.llm\nfrom domain.base_objects.llm.response.response import Response\nfrom domain.base_objects.llm import Request\n"
    new_text = pattern.sub(replacement, text)
    assert new_text == (
        "import engine.domain.base_objects.llm\n"
        "from domain.base_objects.llm.response.response import Response\n"
        "from engine.domain.base_objects.llm import Request\n"
    )


def test_a_module_name_may_be_followed_by_an_attribute_in_a_string():
    pattern = move_layout.name_pattern(["application.engine.session.session_service"])
    names = {"application.engine.session.session_service": "x.session_service"}
    new_text = pattern.sub(
        move_layout.replacement_for(names),
        "PATCH = 'application.engine.session.session_service.User'\n",
    )
    assert new_text == "PATCH = 'x.session_service.User'\n"


def _flow_project(root):
    for folder in (
        "domain",
        "domain/base_objects",
        "domain/base_objects/flow",
        "domain/base_objects/flow/entities",
    ):
        _write(root, folder + "/__init__.py")
    _write(
        root,
        "domain/base_objects/flow/__init__.py",
        'from .flow import Flow\n\n__all__ = ["Flow"]\n',
    )
    _write(root, "domain/base_objects/flow/flow.py", "class Flow:\n    pass\n")
    _write(root, "domain/base_objects/flow/entities/flow_state.py", "class FlowState:\n    pass\n")


def test_the_re_export_of_a_root_object_goes_with_it_to_the_new_package(tmp_path):
    _flow_project(tmp_path)
    report = move_layout.apply_step(
        str(tmp_path),
        "T-12.4",
        apply=True,
    )
    assert report["applied"] is True
    engine_init = _read(tmp_path, "engine/domain/base_objects/flow/__init__.py")
    assert engine_init == 'from .flow import Flow\n\n__all__ = ["Flow"]\n'
    assert _read(tmp_path, "domain/base_objects/flow/__init__.py") == ""
    assert "domain/base_objects/flow/__init__.py" in report["split_inits"]


def test_a_re_export_is_added_to_the_names_a_package_already_has(tmp_path):
    existing = 'from .other import Other\n\n__all__ = ["Other"]\n'
    taken_lines = ["from .flow import Flow"]
    text = move_layout.with_reexports(existing, taken_lines, ["Flow"])
    assert text == 'from .other import Other\nfrom .flow import Flow\n\n__all__ = ["Other", "Flow"]\n'


def test_a_taken_name_leaves_the_all_list_of_the_package_it_leaves():
    lines = [
        'from .flow import Flow',
        'from .other import Other',
        '',
        '__all__ = ["Flow", "Other"]',
    ]
    kept = move_layout.without_names_in_all(lines, ["Flow"])
    assert kept[-1] == '__all__ = ["Other"]'
    assert move_layout.without_names_in_all(['__all__ = ["Flow"]'], ["Flow"]) == []


def test_a_test_that_moves_deeper_gets_a_bigger_parents_index(tmp_path):
    source = """import pathlib
root = pathlib.Path(__file__).resolve().parents[2]
"""
    _write(tmp_path, "tests/engine/application/test_x.py", source)
    pairs = [("tests/application/test_x.py", "tests/engine/application/test_x.py")]
    changed = move_layout.adjust_parent_depths(
        str(tmp_path),
        pairs,
    )
    assert changed == ["tests/engine/application/test_x.py"]
    assert "parents[3]" in _read(tmp_path, "tests/engine/application/test_x.py")


def test_a_test_that_keeps_its_depth_keeps_its_parents_index(tmp_path):
    source = """import pathlib
root = pathlib.Path(__file__).resolve().parents[2]
"""
    _write(tmp_path, "tests/application/test_x.py", source)
    pairs = [("tests/application/test_x.py", "tests/application/test_x.py")]
    assert move_layout.adjust_parent_depths(
        str(tmp_path),
        pairs,
    ) == []
    assert "parents[2]" in _read(tmp_path, "tests/application/test_x.py")
