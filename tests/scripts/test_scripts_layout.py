"""The scripts use the builders of `composition_root` and the inspection of `application`; none imports `old`, and none changes the working directory or leaves a file behind."""
import ast
import os
import sys

from tests.application.engine.assembly.helpers import ROOT

SCRIPTS = os.path.join(ROOT, "scripts")


def _python_files():
    python_files = []
    for folder, _, names in os.walk(SCRIPTS):
        if "__pycache__" in folder:
            continue
        for name in names:
            if name.endswith(".py"):
                python_files.append(os.path.join(folder, name))
    return python_files


def _imports(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    module_names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            module_names.append(node.module)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for imported in node.names:
                module_names.append(imported.name)
    return module_names


def test_no_script_imports_old_or_the_removed_modules():
    for path in _python_files():
        for module in _imports(path):
            assert not module.startswith(("old", "tests.manual")), (path, module)
            assert module not in (
                "composition_root.environment",
                "application.assembly.assemble",
                "application.runtime",
            ), (
                path,
                module,
            )


def test_no_script_changes_the_working_directory():
    for path in _python_files():
        assert "os.chdir" not in open(path, encoding="utf-8").read(), path


def test_the_scripts_that_assemble_the_agent_go_through_the_composition_root():
    for name in ("check_agent.py", "model_tables.py", "run_profile.py"):
        assert "composition_root" in open(
            os.path.join(SCRIPTS, name),
            encoding="utf-8",
        ).read(), name


def test_the_scripts_folder_is_a_package_so_the_tests_can_import_it():
    assert os.path.exists(os.path.join(
        SCRIPTS,
        "__init__.py",
    )) and os.path.exists(os.path.join(
        SCRIPTS,
        "tables",
        "__init__.py",
    ))


def test_script_paths_makes_the_project_importable_and_finds_the_vendored_logging():
    from scripts.script_paths import ScriptPaths
    root = ScriptPaths.install()
    assert os.path.samefile(root, ROOT) and root in sys.path and os.environ.get("LOG_LEVEL")
