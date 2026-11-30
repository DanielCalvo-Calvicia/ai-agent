"""Checks the table of `docs/tasks/T-10_application-layer/old-to-new.md` (T-10.19, the table AS BUILT): every file of `old/application` and of `old/tests` has a row, and every place a row names
exists. It reads `old/` as a list of names only.

    python tests/session_runtime/golden/old_map.py            prints the files with no row and the rows that name a place that does not exist (exit 1 if a file has no row)
"""
import os
import re
import sys
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LAYOUT = os.path.join(ROOT, "docs", "tasks", "T-10_application-layer", "old-to-new.md")
TESTS_ROOT_FILES = (
    "brain_chain.py",
    "budget_table.py",
    "conftest.py",
    "cost_estimate.py",
    "flow_files.py",
    "flow_trace.py",
    "model_table.py",
    "profile_tables.py",
    "step_specs.py",
)


def rows() -> Tuple[Dict[str, str], Dict[str, str]]:
    """(old/application path -> the cell of new places, old/tests file -> the cell of new places) from the two tables of the layout document."""
    text = open(LAYOUT, encoding="utf-8").read()
    application: Dict[str, str] = {}
    tests: Dict[str, str] = {}
    target = None
    for line in text.split("\n"):
        if line.startswith("## `old/application`"):
            target = application
        elif line.startswith("## `old/tests`"):
            target = tests
        match = re.match(r"\|\s*`([^`]+)`\s*\|(.*)\|\s*$", line)
        if target is not None and match:
            target[match.group(1)] = match.group(2)
    return application, tests


def old_files() -> Tuple[List[str], List[str]]:
    old_application = os.path.join(ROOT, "old", "application")
    application = []
    for folder, _, names in os.walk(old_application):
        if "__pycache__" in folder:
            continue
        for name in names:
            if name.endswith(".py") and name != "__init__.py":
                relative_path = os.path.relpath(
                    os.path.join(folder, name),
                    old_application,
                )
                application.append(relative_path.replace(os.sep, "/"))
    tests = []
    for name in os.listdir(os.path.join(ROOT, "old", "tests")):
        if name.endswith(".py"):
            tests.append(name)
    return sorted(application), sorted(tests)


_NAMES: List[str] = []


def _new_names() -> set:
    """The file names anywhere under the folders of the code and of the tests, old layout and new (T-12: the files move, so a bare name is looked for in all of them)."""
    if not _NAMES:
        for top in (
            "application",
            "domain",
            "engine",
            "session_runtime",
            "client_connection",
            os.path.join("tests", "application"),
            os.path.join("tests", "domain"),
            os.path.join("tests", "engine"),
            os.path.join("tests", "session_runtime"),
            os.path.join("tests", "client_connection"),
            os.path.join("tests", "infrastructure"),
        ):
            for _, _, names in os.walk(os.path.join(ROOT, top)):
                _NAMES.extend(names)
    return set(_NAMES)


def missing_places(cell: str) -> List[str]:
    """The paths a cell names (in backticks) that do not exist in the new tree. A bare name (`build_config_objects.py`) is looked for in the folders of the other paths of the row, and in their parents."""
    tokens = [token for token in re.findall(
        r"`([^`]+)`",
        cell,
    ) if "{" not in token and "*" not in token and " " not in token]
    folders = {""}
    for token in tokens:
        if "/" in token:
            folder = os.path.dirname(token.rstrip("/"))
            while folder:
                folders.add(folder)
                folder = os.path.dirname(folder)
            folders.add(os.path.dirname(token.rstrip("/")))
    found = []
    for token in tokens:
        if not ("/" in token or token.endswith(".py")):
            continue
        candidates = [os.path.join(
            folder,
            token,
        ) for folder in folders] + [
            os.path.join("application", token),
            os.path.join("tests", "application", token),
        ]
        if any(os.path.exists(os.path.join(ROOT, candidate)) for candidate in candidates):
            continue
        if "/" not in token and token in _new_names():
            continue
        found.append(token)
    return found


def main() -> int:
    application_rows, test_rows = rows()
    application, tests = old_files()
    no_row = []
    for name in application:
        if name not in application_rows:
            no_row.append(f"old/application/{name}")
    for name in tests:
        if name not in test_rows:
            no_row.append(f"old/tests/{name}")
    for name in no_row:
        print(f"NO ROW: {name}")
    bad = 0
    for label, table in (("application", application_rows), ("tests", test_rows)):
        for old, cell in sorted(table.items()):
            gone = missing_places(cell)
            if gone:
                print(f"{label}: {old} -> not found: {', '.join(gone)}")
                bad += 1
    print(f"\n{len(application)} files of old/application, {len(tests)} of old/tests; {len(no_row)} with no row, {bad} places that do not exist")
    return 1 if no_row or bad else 0


if __name__ == "__main__":
    sys.exit(main())
