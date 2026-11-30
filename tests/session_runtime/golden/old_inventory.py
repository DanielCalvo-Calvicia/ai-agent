"""Lists every case (`test_*` function) of the old test files that T-09.12 marked "application" or "partly ported", and the new test that covers it (T-10.16). It reads the old files as
text (`ast`: the old code is never run or imported). A case is matched to the new test whose name and docstring share the most words; a case below the threshold is printed as a CANDIDATE
GAP, which a person then reads: either a new test covers it under other words (it is written in the notes) or it is a gap to close.

    python tests/session_runtime/golden/old_inventory.py             prints the candidate gaps and the counts
    python tests/session_runtime/golden/old_inventory.py --all       prints every case with its match
"""
import ast
import os
import re
import sys
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OLD_TESTS = os.path.join(ROOT, "old", "tests")
NEW_TESTS = os.path.join(ROOT, "tests")
THRESHOLD = 0.34
STOP = {
    "the",
    "a",
    "an",
    "of",
    "is",
    "are",
    "to",
    "and",
    "in",
    "it",
    "its",
    "for",
    "with",
    "that",
    "not",
    "no",
    "as",
    "on",
    "when",
    "by",
    "be",
    "this",
    "test",
    "from",
    "or",
    "at",
    "one",
    "all",
}

# The files T-09.12 marked as ported or helpers need no case here; the rest are listed in the inventory table of docs/tasks/T-09_domain-base-objects/T-09.12_verification.md.
PORTED_OR_HELPER = {
    "test_flows.py",
    "test_history.py",
    "test_strip_markup.py",
    "brain_chain.py",
    "budget_table.py",
    "conftest.py",
    "cost_estimate.py",
    "flow_files.py",
    "flow_trace.py",
    "model_table.py",
    "profile_tables.py",
    "step_specs.py",
    "test_flow_golden.py",
}


def words(text: str) -> set:
    found_words = set()
    for word in re.findall(
        r"[a-z0-9]+",
        text.lower().replace("_", " "),
    ):
        if word not in STOP and len(word) > 1:
            found_words.add(word)
    return found_words


def cases_of(path: str) -> List[Tuple[str, str]]:
    """(name, docstring) of every test function and test method of a file."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    cases = []
    for node in ast.walk(tree):
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ) and node.name.startswith("test"):
            cases.append((node.name, ast.get_docstring(node) or ""))
    return cases


def new_cases() -> Dict[str, Tuple[set, str]]:
    found: Dict[str, Tuple[set, str]] = {}
    for folder, _, names in os.walk(NEW_TESTS):
        if "__pycache__" in folder or os.sep + "output" in folder:
            continue
        for name in names:
            if name.endswith(".py"):
                path = os.path.join(folder, name)
                for case, doc in cases_of(path):
                    found[f"{os.path.relpath(path, NEW_TESTS)}::{case}"] = (
                        words(case) | words(doc.split(".")[0]),
                        case,
                    )
    return found


def best_match(old_words: set, candidates: Dict[str, Tuple[set, str]]) -> Tuple[float, str]:
    best, where = 0.0, ""
    for key, (new_words, _) in candidates.items():
        if not old_words or not new_words:
            continue
        score = len(old_words & new_words) / len(old_words | new_words)
        if score > best:
            best, where = score, key
    return best, where


def main(argv: List[str]) -> int:
    candidates = new_cases()
    total = gaps = 0
    for name in sorted(os.listdir(OLD_TESTS)):
        if not name.endswith(".py") or name in PORTED_OR_HELPER:
            continue
        for case, doc in cases_of(os.path.join(OLD_TESTS, name)):
            total += 1
            score, where = best_match(
                words(case) | words(doc.split(".")[0]),
                candidates,
            )
            if score < THRESHOLD:
                gaps += 1
            if score < THRESHOLD or "--all" in argv:
                print(f"{'GAP?' if score < THRESHOLD else 'ok  '} {name}::{case}  ->  {where} ({score:.2f})")
    print(f"\n{total} old cases, {gaps} candidate gaps (below {THRESHOLD})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
