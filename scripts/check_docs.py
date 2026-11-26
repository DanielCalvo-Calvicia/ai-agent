"""
Checks that the documents that describe the PRESENT name only paths that exist (T-10.17): every path written in backticks in `README.md`, `CLAUDE.md`, the README of each data folder and `docs/` (not the history:
`docs/tasks`, `docs/decisions`, `docs/proposals`, `docs/setup`, nor the generated `docs/models`) must exist, relative to the project or to the document, unless its line says it is gone
(`was`, `until`, `moved`, `no longer`, `removed`, `replaced`, `old/`, `renamed`, `retired`). A path of the old layout described as present is a path that does not exist, so it is found here.

    python scripts/check_docs.py          prints every document line with a path that does not exist (exit 1 if any)
"""
import os
import re
import sys
from typing import Iterator, List, Optional, Tuple

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

ROOT = ScriptPaths.root()
HISTORY = ("docs/tasks", "docs/decisions", "docs/proposals", "docs/setup", "docs/models")
SUFFIXES = (".py", ".json", ".md", ".txt", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".whl")
GONE = re.compile(
    r"\b(was|were|until|moved|no longer|removed|replaced|renamed|retired|gone|used to|before|old)\b|old/",
    re.IGNORECASE,
)
BACKTICKS = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"\]\(([^)#\s]+)")


SKIPPED_FOLDERS = {".git", "old", "windows", "__pycache__", "node_modules", ".pytest_cache"}
README_FOLDERS = (
    "resources/profiles",
    "resources/flows",
    "resources/step_defs",
    "resources/model_sets",
    "resources/mcps",
    "resources/prompts",
    "resources/schema",
    "resources/config",
    "scripts",
    "tests/manual",
)   # the README of each data folder
TOP_LEVEL = {
    "engine",
    "session_runtime",
    "client_connection",
    "resources",
    "application",
    "domain",
    "infrastructure",
    "composition_root",
    "scripts",
    "tests",
    "docs",
    "profiles",
    "flows",
    "step_defs",
    "model_sets",
    "mcps",
    "prompts",
    "schema",
    "config",
    "k8s",
    "vendor",
    ".github",
    "old",
}
NOT_PATHS = {
    "tools/list",
    "tests/output",
}                              # an MCP method name; a folder the scripts create (git-ignored)
OTHER_REPOSITORIES = (
    "contracts/",
    "shared-logging/",
    "../",
)           # the sibling services of the workspace: not in this repository


# Used by: `main()`; the tests also use it.
# Path: scripts/check_docs.py
# Used for: finding the paths the documents name and checking that each one exists.
class DocPaths:
    root: str
    _paths: Optional[List[str]]

    def __init__(self, root: str = ROOT) -> None:
        self.root = root
        self._paths = None

    def index(self):
        """Every file and folder of the project (not `old/`, the venv or caches) as a path from the root: a document may name `llm/_shared` when its table is about `domain/base_objects/`."""
        if self._paths is None:
            found = set()
            for folder, folders, names in os.walk(self.root):
                folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS]
                relative = os.path.relpath(folder, self.root).replace(os.sep, "/")
                for name in folders + names:
                    found.add(name if relative == "." else f"{relative}/{name}")
            self._paths = found
        return self._paths

    def documents(self) -> Iterator[str]:
        for name in (
            "README.md",
            "CLAUDE.md",
        ) + tuple(f"{folder}/README.md" for folder in README_FOLDERS):
            if os.path.exists(os.path.join(self.root, name)):
                yield name
        for folder, folders, names in os.walk(os.path.join(self.root, "docs")):
            relative = os.path.relpath(folder, self.root).replace(os.sep, "/")
            if any(relative == skipped or relative.startswith(skipped + "/") for skipped in HISTORY):
                folders[:] = []
                continue
            for name in sorted(names):
                if name.endswith(".md"):
                    yield f"{relative}/{name}"

    @staticmethod
    def looks_like_a_path(token: str) -> bool:
        if " " in token.strip() or any(mark in token for mark in "<>*{}$|=,;()") or token.startswith((
            "http",
            "~",
            "-",
            "/",
            "#",
        )) or "://" in token:
            return False
        token = token.rstrip("/")
        if token in NOT_PATHS:
            return False
        if "/" not in token or re.search(r"\s", token):
            return False
        if token.endswith(SUFFIXES):
            return True
        return token.split(
            "/",
            1,
        )[0] in TOP_LEVEL and "." not in token.rsplit(
            "/",
            1,
        )[-1]          # a folder: only when it starts at a folder of the project (`openai/gpt-oss-120b` is a model id)

    def exists(self, token: str, document: str) -> bool:
        stripped_token = token.strip().rstrip("/")
        path = stripped_token.split(":", 1)[0].replace("\\", "/")
        folder = os.path.dirname(os.path.join(self.root, document))
        if path.startswith(OTHER_REPOSITORIES) or any(os.path.exists(os.path.join(
            base,
            path,
        )) for base in (
            self.root,
            folder,
        )):
            return True
        return any(known in (
            path,
            path + ".py",
        ) or known.endswith((
            "/" + path,
            "/" + path + ".py",
        )) for known in self.index())

    def problems(self) -> List[Tuple[str, int, str]]:
        found: List[Tuple[str, int, str]] = []
        for document in self.documents():
            with open(
                os.path.join(self.root, document),
                encoding="utf-8",
            ) as document_file:
                lines = document_file.read().split("\n")
            in_code = False
            for number, line in enumerate(lines, 1):
                if line.strip().startswith("```"):
                    in_code = not in_code
                    continue
                if in_code or GONE.search(line) or "outside this repository" in line:
                    continue
                tokens = BACKTICKS.findall(line) + [link for link in LINK.findall(line) if not link.startswith((
                    "http",
                    "mailto",
                ))]
                for token in tokens:
                    if self.looks_like_a_path(token) and not self.exists(token, document):
                        found.append((document, number, token))
        return found


def main(argv: List[str] = ()) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    problems = DocPaths().problems()
    for document, number, token in problems:
        print(f"{document}:{number}: {token}")
    if problems:
        print(f"\n{len(problems)} path(s) that do not exist")
        return 1
    print("ok: every path named in the documents exists")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
