"""
Does one step of the move of T-12: `git mv` of the files of the plan and every import rewritten, in production code, tests and scripts.

    python scripts/move_layout.py --step T-12.5            dry run: what would move and what would change (nothing is written)
    python scripts/move_layout.py --step T-12.5 --apply    does it

The steps are T-12.4 (engine/domain), T-12.5 (session_runtime/domain), T-12.6 (engine/application), T-12.7 (session_runtime/application), T-12.8 (the adapters and
client_connection) and T-12.9 (the eight data folders into `resources/`). T-12.10 (`composition_root`) is written by hand. The plan is `tests/architecture/layout_rules.py`.

What it does, in order: refuses when a source is missing or a target exists; moves the files (`git mv` in a git repository, a rename otherwise); moves the tests that sit
beside what moved (a test whose name is `test_<name>.py` goes next to `<name>.py`; one that cannot be matched stays and is listed); creates an empty `__init__.py` in each new
folder; rewrites `import a.b`, `from a.b import c` (also when `c` is a module that left the package), dotted names in strings and the paths of the moved files, in every `.py`
of the project and in the documents that describe the present; removes the old folders that are left with nothing; compiles what it touched. The documents' folder names
(`application/engine/flow/`) are not rewritten: run `python scripts/check_docs.py` and fix the lines it prints.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.layout_steps import ALL_STEPS, RESOURCE_FOLDERS, RESOURCE_STEP, SOURCE_STEPS, moves_of_step  # noqa: E402
from scripts.script_paths import ScriptPaths  # noqa: E402
from tests.architecture.layout_rules import LEGACY_FOLDERS, load_python_files, module_name_of, plan_of  # noqa: E402

CODE_FOLDERS = (
    "domain",
    "application",
    "infrastructure",
    "composition_root",
    "engine",
    "session_runtime",
    "client_connection",
    "tests",
    "scripts",
)
KEPT_AS_THEY_ARE = (
    "tests/architecture/",
    "scripts/check_layout.py",
    "scripts/layout_steps.py",
    "scripts/move_layout.py",
    "tests/scripts/test_check_layout.py",
    "tests/scripts/test_move_layout.py",
    "tests/architecture/domain_guard/layout_rules.py",
    "tests/domain/tree_builder.py",
    "tests/domain/test_layers.py",
    "tests/domain/test_shape.py",
    "tests/domain/test_purity.py",
    "tests/domain/test_schema.py",
    "tests/architecture/application_guard/layout_rules.py",
    "tests/application/test_layers.py",
    "tests/application/test_shape.py",
    "tests/application/test_purity.py",
)   # the plan itself and the guard tests that build invented trees with the OLD names: rewriting their strings would break them
HISTORY_FOLDERS = (
    "docs/tasks",
    "docs/decisions",
    "docs/proposals",
    "docs/setup",
    "docs/models",
)
SKIPPED_PARTS = {
    "__pycache__",
    ".git",
    "old",
    "windows",
}
FROM_IMPORT_LINE = re.compile(r"^(\s*)from ([\w.]+) import ([\w, ]+?)(\s*#.*)?$")
FROM_IMPORT_PARENTHESIS = re.compile(r"^\s*from ([\w.]+) import \(")


def package_name_of(init_path: str) -> str:
    folder = os.path.dirname(init_path)
    return folder.replace("/", ".")


def module_pairs_of(moves: List[Tuple[str, str]]) -> Tuple[Dict[str, str], Dict[str, str]]:
    """(old module -> new module for every moved module, old package -> new package for every moved `__init__.py`)."""
    modules: Dict[str, str] = {}
    packages: Dict[str, str] = {}
    for old_path, new_path in moves:
        if not old_path.endswith(".py"):
            continue
        if old_path.endswith("__init__.py"):
            packages[package_name_of(old_path)] = package_name_of(new_path)
        else:
            modules[module_name_of(old_path)] = module_name_of(new_path)
    return modules, packages


def alternatives_of(names) -> str:
    longest_first = sorted(
        names,
        key=len,
        reverse=True,
    )
    return "|".join(re.escape(name) for name in longest_first)


def name_pattern(module_names, package_names=()) -> Optional["re.Pattern[str]"]:
    """One regular expression for every old dotted name, not part of a longer name.

    A module name may be followed by an attribute (`a.b.c.Thing` in a string). A package name may not be followed by `.name` of a lower-case word: that is a
    module of the package, which moves (or not) on its own, so `a.b` must not eat the start of `a.b.c`.
    """
    pieces: List[str] = []
    if module_names:
        pieces.append("(?:" + alternatives_of(module_names) + r")(?![\w])")
    if package_names:
        pieces.append("(?:" + alternatives_of(package_names) + r")(?!\w|\.[a-z_])")
    if not pieces:
        return None
    return re.compile(r"(?<![\w.])(?:" + "|".join(pieces) + ")")


def split_alias(piece: str) -> Tuple[str, str]:
    """('name', 'as alias' or '') of one piece of an import list."""
    pieces = piece.strip().split(" as ")
    if len(pieces) == 2:
        return pieces[0].strip(), " as " + pieces[1].strip()
    return pieces[0].strip(), ""


def rewrite_package_imports(text: str, modules: Dict[str, str]) -> Tuple[str, List[str]]:
    """`from pkg import name` where `pkg.name` is a module that moved to ANOTHER package becomes `from newpkg import name`.

    Only single-line imports are rewritten; a parenthesised import of a moved module is returned in the list of lines that need a hand.
    """
    unresolved: List[str] = []
    out_lines: List[str] = []
    for line in text.split("\n"):
        match = FROM_IMPORT_LINE.match(line)
        if match is None:
            parenthesis = FROM_IMPORT_PARENTHESIS.match(line)
            if parenthesis is not None:
                prefix = parenthesis.group(1) + "."
                if any(module.startswith(prefix) for module in modules):
                    unresolved.append(line.strip())
            out_lines.append(line)
            continue
        indent, package, names_text, comment = match.groups()
        comment = comment or ""
        groups: Dict[str, List[str]] = {}
        order: List[str] = []
        moved_any = False
        for piece in names_text.split(","):
            name, alias = split_alias(piece)
            full_name = package + "." + name
            target_package = package
            if full_name in modules:
                new_package, _ = modules[full_name].rsplit(".", 1)
                if new_package != package:
                    target_package = new_package
                    moved_any = True
            if target_package not in groups:
                groups[target_package] = []
                order.append(target_package)
            groups[target_package].append(name + alias)
        if not moved_any:
            out_lines.append(line)
            continue
        for target_package in order:
            out_lines.append(f"{indent}from {target_package} import {', '.join(groups[target_package])}{comment}")
    return "\n".join(out_lines), unresolved


def rewrite_text(
    text: str,
    pattern: Optional["re.Pattern[str]"],
    names: Dict[str, str],
    modules: Dict[str, str],
    path_pairs: Dict[str, str],
) -> Tuple[str, List[str]]:
    """The text with the imports, the dotted names and the paths of the moved files rewritten, and the lines that need a hand."""
    new_text, unresolved = rewrite_package_imports(text, modules)
    if pattern is not None:
        new_text = pattern.sub(
            replacement_for(names),
            new_text,
        )
    for old_path in sorted(
        path_pairs,
        key=len,
        reverse=True,
    ):
        if old_path in new_text:
            new_text = re.sub(
                r"(?<![\w/.])" + re.escape(old_path) + r"(?![\w])",
                path_pairs[old_path],
                new_text,
            )
    return new_text, unresolved


def replacement_for(names: Dict[str, str]):
    """A replacement function for `re.sub` that looks the matched name up."""

    def replacement(match: "re.Match[str]") -> str:
        return names[match.group(0)]

    return replacement


RELATIVE_REEXPORT = re.compile(r"^from \.(\w+) import ([\w, ]+?)\s*$")
ALL_LINE = re.compile(r"^__all__ = \[(.*)\]\s*$")
QUOTED_NAME = re.compile(r"[\"'](\w+)[\"']")


def names_of_all(line: str) -> List[str]:
    return QUOTED_NAME.findall(line)


def all_line_of(names: List[str]) -> str:
    quoted = ", ".join('"' + name + '"' for name in names)
    return "__all__ = [" + quoted + "]"


def without_names_in_all(lines: List[str], taken: List[str]) -> List[str]:
    """The lines of an `__init__.py` with the taken names removed from its `__all__` (the line goes when nothing is left)."""
    kept: List[str] = []
    for line in lines:
        match = ALL_LINE.match(line)
        if match is None:
            kept.append(line)
            continue
        remaining = [name for name in names_of_all(line) if name not in taken]
        if remaining:
            kept.append(all_line_of(remaining))
    return kept


def init_text_of(lines: List[str]) -> str:
    """The text of an `__init__.py` from its lines: no blank lines at the end, nothing at all when nothing is left."""
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def with_reexports(existing: str, taken_lines: List[str], taken_names: List[str]) -> str:
    lines = existing.split("\n") if existing else []
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    all_index = -1
    for index, line in enumerate(lines):
        if ALL_LINE.match(line):
            all_index = index
    if all_index >= 0:
        names = names_of_all(lines[all_index]) + taken_names
        insert_at = all_index
        while insert_at > 0 and not lines[insert_at - 1].strip():
            insert_at -= 1
        lines = lines[:insert_at] + taken_lines + [""] + [all_line_of(names)] + lines[all_index + 1:]
    else:
        if lines:
            lines.append("")
        lines = lines + taken_lines + ["", all_line_of(taken_names)]
    return init_text_of(lines)


def reexported_names(root: str, moves: List[Tuple[str, str]]) -> Dict[str, str]:
    """{`old.package.Name`: `new.package.Name`} for every name a package re-exports whose module goes to another package. Read before the files move.

    `from domain.base_objects.flow import Flow` keeps working after `flow.py` leaves: the import is rewritten to the package that now re-exports `Flow`.
    """
    move_map = dict(moves)
    pairs: Dict[str, str] = {}
    for old_path, new_path in moves:
        if old_path.endswith("__init__.py") or not old_path.endswith(".py"):
            continue
        old_init = os.path.dirname(old_path) + "/__init__.py"
        target_init = os.path.dirname(new_path) + "/__init__.py"
        init_now = move_map.get(old_init, old_init)
        init_full = os.path.join(root, old_init)
        if init_now == target_init or not os.path.isfile(init_full):
            continue
        module = os.path.basename(old_path)[: -len(".py")]
        old_package = os.path.dirname(old_path).replace("/", ".")
        new_package = os.path.dirname(new_path).replace("/", ".")
        for line in open(init_full, encoding="utf-8").read().split("\n"):
            match = RELATIVE_REEXPORT.match(line)
            if match is not None and match.group(1) == module:
                for piece in match.group(2).split(","):
                    name = piece.strip()
                    pairs[old_package + "." + name] = new_package + "." + name
    return pairs


def split_reexports(root: str, moves: List[Tuple[str, str]]) -> List[str]:
    """A package whose root object goes to another package takes its re-export with it.

    `domain/base_objects/flow/__init__.py` says `from .flow import Flow`; when `flow.py` goes to `engine/` and the `__init__.py` stays behind, the line moves to the
    `__init__.py` of the new package and leaves the old one. Returns the `__init__.py` files that changed.
    """
    move_map = dict(moves)
    changed: List[str] = []
    for old_path, new_path in moves:
        if old_path.endswith("__init__.py") or not old_path.endswith(".py"):
            continue
        old_init = os.path.dirname(old_path) + "/__init__.py"
        init_now = move_map.get(old_init, old_init)
        target_init = os.path.dirname(new_path) + "/__init__.py"
        init_full = os.path.join(root, init_now)
        if init_now == target_init or not os.path.isfile(init_full):
            continue
        module = os.path.basename(old_path)[: -len(".py")]
        taken_lines: List[str] = []
        taken_names: List[str] = []
        kept_lines: List[str] = []
        for line in open(init_full, encoding="utf-8").read().split("\n"):
            match = RELATIVE_REEXPORT.match(line)
            if match is not None and match.group(1) == module:
                taken_lines.append(line)
                for piece in match.group(2).split(","):
                    taken_names.append(piece.strip())
            else:
                kept_lines.append(line)
        if not taken_lines:
            continue
        with open(init_full, "w", encoding="utf-8", newline="\n") as init_file:
            init_file.write(init_text_of(without_names_in_all(kept_lines, taken_names)))
        target_full = os.path.join(root, target_init)
        existing = ""
        if os.path.isfile(target_full):
            existing = open(target_full, encoding="utf-8").read()
        os.makedirs(
            os.path.dirname(target_full),
            exist_ok=True,
        )
        with open(target_full, "w", encoding="utf-8", newline="\n") as target_file:
            target_file.write(with_reexports(existing, taken_lines, taken_names))
        changed.extend([init_now, target_init])
    return sorted(set(changed))


# ---------------------------------------------------------------------------------------------------------------------
# What moves
# ---------------------------------------------------------------------------------------------------------------------
def old_source_files(root: str) -> Dict[str, str]:
    return load_python_files(
        LEGACY_FOLDERS,
        Path(root),
    )


def legacy_test_files(root: str) -> List[str]:
    """The `test_*.py` files under `tests/domain`, `tests/application` and `tests/infrastructure`."""
    found: List[str] = []
    for folder in LEGACY_FOLDERS:
        top = os.path.join(root, "tests", folder)
        for current, directories, names in os.walk(top):
            if "__pycache__" in current:
                continue
            for name in sorted(names):
                if name.startswith("test_") and name.endswith(".py"):
                    relative = os.path.relpath(
                        os.path.join(current, name),
                        root,
                    ).replace(
                        os.sep,
                        "/",
                    )
                    found.append(relative)
    return sorted(found)


def normalised_source_folder(old_path: str) -> str:
    """The folder of a source file without its legacy top folder and without `base_objects/`, to compare with the folder of a test."""
    parts = old_path.split("/")[1:-1]
    kept = [part for part in parts if part != "base_objects"]
    return "/".join(kept)


def source_of_test(test_path: str, stems: Dict[str, List[str]]) -> Optional[str]:
    """The old path of the source file a test is about, from its name, or None when it cannot be told."""
    name = os.path.basename(test_path)[len("test_"): -len(".py")]
    candidates = stems.get(name, [])
    if len(candidates) == 1:
        return candidates[0]
    parts = test_path.split("/")
    test_folder = "/".join(parts[2:-1])
    matching: List[str] = []
    for candidate in candidates:
        source_folder = normalised_source_folder(candidate)
        if source_folder == test_folder or source_folder.startswith(test_folder + "/"):
            matching.append(candidate)
    if len(matching) == 1:
        return matching[0]
    return None


def test_moves_of_step(root: str, places: Dict[str, str], step: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    """(the (old, new) pairs of the tests that move with this step, the tests that cannot be matched to a source)."""
    stems: Dict[str, List[str]] = {}
    for old_path in places:
        if old_path.endswith("__init__.py"):
            continue
        stem = os.path.basename(old_path)[: -len(".py")]
        stems.setdefault(stem, []).append(old_path)
    pairs: List[Tuple[str, str]] = []
    unmatched: List[str] = []
    for test_path in legacy_test_files(root):
        source = source_of_test(test_path, stems)
        if source is None:
            unmatched.append(test_path)
            continue
        new_source = places[source]
        if moves_of_step({source: new_source}, step):
            new_test = "tests/" + os.path.dirname(new_source) + "/" + os.path.basename(test_path)
            pairs.append((test_path, new_test))
    return pairs, unmatched


def resource_moves(root: str) -> List[Tuple[str, str]]:
    """Every file of the eight data folders, to the same path under `resources/`."""
    pairs: List[Tuple[str, str]] = []
    for folder in RESOURCE_FOLDERS:
        top = os.path.join(root, folder)
        for current, directories, names in os.walk(top):
            if "__pycache__" in current:
                continue
            for name in sorted(names):
                relative = os.path.relpath(
                    os.path.join(current, name),
                    root,
                ).replace(os.sep, "/")
                pairs.append((relative, "resources/" + relative))
    return sorted(pairs)


def plan_step(root: str, step: str) -> Dict[str, object]:
    """Everything a step would do, without doing it: the moves, the test moves, the tests left, the files to rewrite."""
    if step == RESOURCE_STEP:
        return {
            "moves": resource_moves(root),
            "test_moves": [],
            "unmatched_tests": [],
        }
    old_files = old_source_files(root)
    places, uncovered, shared = plan_of(list(old_files))
    moves = moves_of_step(places, step)
    test_moves, unmatched = test_moves_of_step(root, places, step)
    return {
        "moves": moves,
        "test_moves": test_moves,
        "unmatched_tests": unmatched,
    }


def python_files_to_rewrite(root: str) -> List[str]:
    found: List[str] = []
    for folder in CODE_FOLDERS:
        top = os.path.join(root, folder)
        for current, directories, names in os.walk(top):
            parts = set(current.replace(os.sep, "/").split("/"))
            if parts & SKIPPED_PARTS:
                continue
            for name in names:
                if name.endswith(".py"):
                    full = os.path.join(current, name)
                    relative = os.path.relpath(full, root).replace(os.sep, "/")
                    if not relative.startswith(KEPT_AS_THEY_ARE):
                        found.append(relative)
    return sorted(found)


def document_files_to_rewrite(root: str) -> List[str]:
    """README.md, CLAUDE.md and the documents of `docs/` that describe the present (not the history folders)."""
    found: List[str] = []
    for name in ("README.md", "CLAUDE.md", "docs/tasks/T-10_application-layer/old-to-new.md"):
        if os.path.isfile(os.path.join(root, name)):
            found.append(name)
    for folder in (
        "profiles",
        "flows",
        "step_defs",
        "model_sets",
        "mcps",
        "prompts",
        "schema",
        "config",
        "resources",
    ):
        readme = folder + "/README.md"
        if os.path.isfile(os.path.join(root, readme)):
            found.append(readme)
    docs = os.path.join(root, "docs")
    for current, directories, names in os.walk(docs):
        relative_folder = os.path.relpath(current, root).replace(os.sep, "/")
        if relative_folder.startswith(HISTORY_FOLDERS):
            continue
        for name in names:
            if name.endswith(".md"):
                found.append(relative_folder + "/" + name)
    return sorted(found)


# ---------------------------------------------------------------------------------------------------------------------
# Doing it
# ---------------------------------------------------------------------------------------------------------------------
def refusals(root: str, pairs: List[Tuple[str, str]]) -> List[str]:
    problems: List[str] = []
    seen_targets: Set[str] = set()
    for old_path, new_path in pairs:
        if not os.path.isfile(os.path.join(root, old_path)):
            problems.append(f"the source is missing: {old_path}")
        if os.path.exists(os.path.join(root, new_path)):
            problems.append(f"the target exists: {new_path}")
        if new_path in seen_targets:
            problems.append(f"two files go to {new_path}")
        seen_targets.add(new_path)
    return problems


def is_git_repository(root: str) -> bool:
    return os.path.isdir(os.path.join(root, ".git"))


def move_file(root: str, old_path: str, new_path: str, use_git: bool) -> None:
    target = os.path.join(root, new_path)
    os.makedirs(
        os.path.dirname(target),
        exist_ok=True,
    )
    if use_git:
        completed = subprocess.run(
            ["git", "mv", old_path, new_path],
            cwd=root,
            capture_output=True,
            text=True,
        )
        if completed.returncode == 0:
            return
    shutil.move(
        os.path.join(root, old_path),
        target,
    )


PARENTS_INDEX = re.compile(r"\.parents\[(\d+)\]")


def adjust_parent_depths(root: str, pairs: List[Tuple[str, str]]) -> List[str]:
    """`Path(__file__).parents[N]` counts folders up from the file: a file that moved deeper needs a bigger N. Returns the files changed."""
    changed: List[str] = []
    for old_path, new_path in pairs:
        if not new_path.endswith(".py"):
            continue
        depth_change = new_path.count("/") - old_path.count("/")
        if depth_change == 0:
            continue
        full = os.path.join(root, new_path)
        text = open(full, encoding="utf-8").read()
        if "parents[" not in text:
            continue

        def deeper(match: "re.Match[str]") -> str:
            return ".parents[" + str(int(match.group(1)) + depth_change) + "]"

        new_text = PARENTS_INDEX.sub(deeper, text)
        if new_text != text:
            with open(full, "w", encoding="utf-8", newline="\n") as target:
                target.write(new_text)
            changed.append(new_path)
    return changed


def ensure_packages(root: str, new_paths: List[str]) -> List[str]:
    """An empty `__init__.py` in every folder of the new paths that has none (the top folders `engine`, `session_runtime`... too). Returns the files created."""
    created: List[str] = []
    for new_path in new_paths:
        if not new_path.endswith(".py"):
            continue
        parts = new_path.split("/")[:-1]
        for depth in range(
            1,
            len(parts) + 1,
        ):
            folder = "/".join(parts[:depth])
            init_path = folder + "/__init__.py"
            if not os.path.isfile(os.path.join(root, init_path)):
                with open(
                    os.path.join(root, init_path),
                    "w",
                    encoding="utf-8",
                    newline="\n",
                ) as init_file:
                    init_file.write("")
                created.append(init_path)
    return created


def prune_empty_folders(root: str, old_paths: List[str]) -> List[str]:
    """Removes the old folders that hold nothing but caches and an empty `__init__.py`, from the deepest up. Returns the folders removed."""
    folders: Set[str] = set()
    for old_path in old_paths:
        folder = os.path.dirname(old_path)
        while folder:
            folders.add(folder)
            folder = os.path.dirname(folder)
    removed: List[str] = []
    for folder in sorted(
        folders,
        key=len,
        reverse=True,
    ):
        full = os.path.join(root, folder)
        if not os.path.isdir(full):
            continue
        remaining = [name for name in os.listdir(full) if name != "__pycache__"]
        if remaining == ["__init__.py"]:
            init_text = open(
                os.path.join(full, "__init__.py"),
                encoding="utf-8",
            ).read()
            if init_text.strip():
                continue
            remaining = []
        if remaining:
            continue
        shutil.rmtree(full)
        removed.append(folder)
    return removed


def apply_step(root: str, step: str, apply: bool) -> Dict[str, object]:
    """Plans the step and, when `apply` is true, does it. Returns what was found and done (nothing is written on a dry run)."""
    plan = plan_step(root, step)
    pairs = list(plan["moves"]) + list(plan["test_moves"])
    problems = refusals(root, pairs)
    extra_modules = reexported_names(
        root,
        list(plan["moves"]),
    )
    report: Dict[str, object] = {
        "step": step,
        "moves": plan["moves"],
        "test_moves": plan["test_moves"],
        "unmatched_tests": plan["unmatched_tests"],
        "problems": problems,
        "applied": False,
        "rewritten": [],
        "unresolved": [],
        "created_inits": [],
        "split_inits": [],
        "removed_folders": [],
        "syntax_errors": [],
    }
    if problems or not apply:
        report["rewritten"] = files_that_would_change(root, pairs, extra_modules)
        return report
    use_git = is_git_repository(root)
    for old_path, new_path in pairs:
        move_file(root, old_path, new_path, use_git)
    new_paths = [new_path for _, new_path in pairs]
    report["split_inits"] = split_reexports(
        root,
        list(plan["moves"]),
    )
    report["created_inits"] = ensure_packages(root, new_paths)
    rewritten, unresolved = rewrite_project(root, pairs, extra_modules)
    rewritten = rewritten + adjust_parent_depths(root, pairs)
    report["rewritten"] = rewritten
    report["unresolved"] = unresolved
    report["removed_folders"] = prune_empty_folders(root, [old_path for old_path, _ in pairs])
    report["syntax_errors"] = compile_files(root, rewritten + new_paths)
    report["applied"] = True
    return report


def rewrite_tools(pairs: List[Tuple[str, str]], extra_modules: Dict[str, str]):
    modules, packages = module_pairs_of(pairs)
    modules.update(extra_modules)
    names: Dict[str, str] = {}
    names.update(packages)
    names.update(modules)
    path_pairs: Dict[str, str] = {}
    for old_path, new_path in pairs:
        if old_path.endswith(".py"):
            path_pairs[old_path] = new_path
    pattern = name_pattern(
        list(modules),
        list(packages),
    )
    return pattern, names, modules, path_pairs


def files_that_would_change(root: str, pairs: List[Tuple[str, str]], extra_modules: Dict[str, str]) -> List[str]:
    """The files (by their path today) whose text a step would change. A moved file is counted under its OLD path."""
    pattern, names, modules, path_pairs = rewrite_tools(pairs, extra_modules)
    moved = {old_path: new_path for old_path, new_path in pairs}
    changing: List[str] = []
    for relative in python_files_to_rewrite(root) + document_files_to_rewrite(root):
        full = os.path.join(root, relative)
        text = open(full, encoding="utf-8").read()
        new_text, _ = rewrite_text(text, pattern, names, modules, path_pairs)
        if new_text != text:
            changing.append(relative)
    for relative in moved:
        if relative.endswith(".py") and relative not in changing:
            full = os.path.join(root, relative)
            text = open(full, encoding="utf-8").read()
            new_text, _ = rewrite_text(text, pattern, names, modules, path_pairs)
            if new_text != text:
                changing.append(relative)
    return sorted(changing)


def rewrite_project(root: str, pairs: List[Tuple[str, str]], extra_modules: Dict[str, str]) -> Tuple[List[str], List[str]]:
    """Rewrites the project after the files moved. Returns (the files rewritten, the lines that need a hand)."""
    pattern, names, modules, path_pairs = rewrite_tools(pairs, extra_modules)
    rewritten: List[str] = []
    unresolved: List[str] = []
    for relative in python_files_to_rewrite(root) + document_files_to_rewrite(root):
        full = os.path.join(root, relative)
        text = open(full, encoding="utf-8").read()
        new_text, hand_lines = rewrite_text(text, pattern, names, modules, path_pairs)
        for line in hand_lines:
            unresolved.append(f"{relative}: {line}")
        if new_text != text:
            with open(full, "w", encoding="utf-8", newline="\n") as target:
                target.write(new_text)
            rewritten.append(relative)
    return rewritten, unresolved


def compile_files(root: str, relative_paths: List[str]) -> List[str]:
    """The files that do not compile (read and compiled in memory: nothing is written, no bytecode is left behind)."""
    errors: List[str] = []
    for relative in sorted(set(relative_paths)):
        if not relative.endswith(".py"):
            continue
        full = os.path.join(root, relative)
        if not os.path.isfile(full):
            continue
        source = open(full, encoding="utf-8").read()
        try:
            compile(source, relative, "exec")
        except SyntaxError as error:
            errors.append(f"{relative}:{error.lineno}: {error.msg}")
    return errors


def report_lines(report: Dict[str, object]) -> List[str]:
    lines: List[str] = []
    mode = "applied" if report["applied"] else "dry run"
    lines.append(f"step {report['step']} ({mode})")
    lines.append(f"  files that move: {len(report['moves'])}")
    lines.append(f"  tests that move with them: {len(report['test_moves'])}")
    lines.append(f"  tests that could not be matched (they stay, T-12.21 places them): {len(report['unmatched_tests'])}")
    lines.append(f"  files whose text changes: {len(report['rewritten'])}")
    for problem in report["problems"]:
        lines.append(f"  REFUSED: {problem}")
    for line in report["unresolved"]:
        lines.append(f"  needs a hand: {line}")
    for error in report["syntax_errors"]:
        lines.append(f"  SYNTAX: {error}")
    if report["applied"]:
        lines.append(
            f"  __init__.py created: {len(report['created_inits'])}; re-exports split between packages: {len(report['split_inits'])}; "
            f"old folders removed: {len(report['removed_folders'])}"
        )
        lines.append("  next: python -m pytest tests, python scripts/check_docs.py, python scripts/check_layout.py")
    return lines


def main(argv: List[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    if "--step" not in argv:
        print(__doc__)
        return 2
    step = argv[argv.index("--step") + 1]
    if step not in ALL_STEPS:
        print(f"unknown step {step}; the steps are {', '.join(ALL_STEPS)}")
        return 2
    report = apply_step(
        ScriptPaths.root(),
        step,
        "--apply" in argv,
    )
    for line in report_lines(report):
        print(line)
    if report["problems"] or report["syntax_errors"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
