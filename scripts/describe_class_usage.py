"""
Writes, above every top-level class of `engine/`, `session_runtime/`, `client_connection/`, `composition_root/` and `scripts/`, and above every top-level function of the `helpers/`
modules of their `application/` folders (T-11.9, the three modules T-12.22), three comment lines that say where the class or function is used and what it is used for (T-11.5):

    # Used by: `FlowBuilder`, `StepBuilder` (and 3 more); also used by the tests.
    # Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/selector/step_builder.py and 3 more files.
    # Used for: the first sentence of the docstring of the class.
    class ToolServers:

"Used by" and "Path" are worked out from the imports of the real files (a class or function counts as used by a file only when the file imports it, or defines it, and names it
in code), so they cannot be written by hand and go stale. "Used for" is the first sentence of the docstring; a class with no docstring has its sentence in
`CLASSES_WITHOUT_A_DOCSTRING`; a function of a helpers module must have a docstring.

    python scripts/describe_class_usage.py            checks: lists the files whose comments differ (exit 1 if any)
    python scripts/describe_class_usage.py --write    rewrites the comments

`tests/scripts/test_describe_class_usage.py` fails when a comment differs from this output.
"""
import ast
import os
import re
import sys
import textwrap
from typing import Dict, List, Optional, Set, Tuple

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

ROOT = ScriptPaths.root()
PRODUCTION_FOLDERS = (
    "engine",
    "session_runtime",
    "client_connection",
    "composition_root",
    "scripts",
)
TEST_FOLDER = "tests"
HELPERS_FOLDER = "helpers"
LINE_WIDTH = 160
MAXIMUM_USERS_LISTED = 10
MAXIMUM_PATHS_LISTED = 8
SENTENCE_LIMIT = 230
FIRST_LINE_START = "# Used by:"

CLASSES_WITHOUT_A_DOCSTRING: Dict[str, str] = {
    "EndSessionRequestDTO": "the body of `POST /session/end`: the id of the session to close",
    "EndSessionResponseDTO": "the answer of `POST /session/end`",
    "MessageReceivedRequestDTO": "the body of `POST /session/message`: the session, the user's message and the optional profile fields",
    "MessageReceivedResponseDTO": "the answer of `POST /session/message`: what to say, the movements and whether the agent waits for the user",
    "StartSessionRequestDTO": "the body of `POST /session/start`: who starts the session",
    "StartSessionResponseDTO": "the answer of `POST /session/start`",
    "LLMOutboundPort": "the port through which the application asks a language model for an answer and checks that a provider is configured",
    "OpenAIModels": "the ids of the OpenAI models the agent knows",
    "GoogleModels": "the ids of the Google models the agent knows",
    "AnthropicModels": "the ids of the Anthropic models the agent knows",
    "MistralModels": "the ids of the Mistral models the agent knows",
    "GroqModels": "the ids of the Groq models the agent knows",
    "CohereModels": "the ids of the Cohere models the agent knows",
    "OllamaModels": "the ids of the Ollama models the agent knows",
    "Envelope": "building the answer envelope (`action`, `status`, `message`, `data`, `timestamp`) that every route returns",
    "McpAvailabilityCheck": "the optional check (log only) that each configured MCP server can be reached",
    "FollowUp": "the result of following an MCP job to its end: the final answer, the outcome and how many reads it took",
    "JobProtocol": "the interface of a job protocol: how to detect, read and cancel the jobs an MCP server answers with",
    "DynamicsPending": "the job protocol of the `pending` note of the Dynamics service",
    "DynamicsV1": "the job protocol `dynamics_v1` of the Dynamics service: jobs that answer `running` and are read until they are done",
    "LangfuseUsageReporter": "sending the traces of the model and tool calls to Langfuse, in the background",
    "CheckAgent": "the script that assembles every profile, flow, step and model set and prints each problem, or the detail of one profile",
    "DocPaths": "finding the paths the documents name and checking that each one exists",
    "DescribeClassUsage": "writing, above every class, the comment that says where it is used and what it is used for",
    "DescribeLayers": "writing the trees of `domain.md` and `application.md` from the real files",
    "StepUsage": "the calls and the tokens of one step, for the cost estimates",
    "ProfileTables": "building the tables of `docs/models/profiles.md`, one per profile",
}


# Used by: `main()`.
# Path: scripts/describe_class_usage.py
# Used for: writing, above every class, the comment that says where it is used and what it is used for.
class DescribeClassUsage:
    root: str
    _modules: Dict[str, str]
    _trees: Dict[str, ast.Module]
    _sources: Dict[str, str]

    def __init__(self, root: str = ROOT) -> None:
        self.root = root
        self._modules = {}
        self._trees = {}
        self._sources = {}
        self._load()

    # -- reading the files --------------------------------------------------------------------------------------------------------------

    def _python_files(self, top_folder: str) -> List[str]:
        found = []
        for folder, _, names in os.walk(os.path.join(self.root, top_folder)):
            if "__pycache__" in folder:
                continue
            for name in sorted(names):
                if name.endswith(".py"):
                    found.append(os.path.relpath(
                        os.path.join(folder, name),
                        self.root,
                    ).replace(
                        os.sep,
                        "/",
                    ))
        return found

    @staticmethod
    def _module_name(path: str) -> str:
        parts = path[:-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        return ".".join(parts)

    def _load(self) -> None:
        for top_folder in PRODUCTION_FOLDERS + (TEST_FOLDER,):
            for path in self._python_files(top_folder):
                with open(
                    os.path.join(self.root, path),
                    encoding="utf-8",
                    newline="",
                ) as handle:
                    source = handle.read().replace("\r\n", "\n")
                self._sources[path] = source
                self._trees[path] = ast.parse(source)
                self._modules[self._module_name(path)] = path

    # -- what a name in an import means ---------------------------------------------------------------------------------------------------

    def _top_level_classes(self, path: str) -> List[ast.ClassDef]:
        return [node for node in self._trees[path].body if isinstance(node, ast.ClassDef)]

    @staticmethod
    def _is_helpers_module(path: str) -> bool:
        """The modules of functions of an `application/` folder (of any of the three modules): the ones in a `helpers/` folder (T-11.8)."""
        return "/application/" in "/" + path and "/" + HELPERS_FOLDER + "/" in "/" + path

    def _top_level_functions(self, path: str) -> List[ast.AST]:
        """The functions that get a comment: the top-level functions of a helpers module of `application/`."""
        if not self._is_helpers_module(path):
            return []
        return [node for node in self._trees[path].body if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        )]

    def _described_definitions(self, path: str) -> List[ast.AST]:
        """The classes and the functions of a file that get a comment."""
        return list(self._top_level_classes(path)) + list(self._top_level_functions(path))

    def _imports_of(self, path: str) -> Dict[str, Tuple[str, str]]:
        """local name -> (module name, original name) for every `from module import name [as alias]` of a file."""
        bindings: Dict[str, Tuple[str, str]] = {}
        package = self._module_name(path).split(".")
        if not path.endswith("__init__.py"):
            package = package[:-1]
        for node in self._trees[path].body:
            if not isinstance(node, ast.ImportFrom):
                continue
            if node.level:
                base = package[:len(package) - (node.level - 1)]
                module = ".".join(base + (node.module.split(".") if node.module else []))
            else:
                module = node.module or ""
            for alias in node.names:
                bindings[alias.asname or alias.name] = (module, alias.name)
        return bindings

    def _defining_file(self, module: str, name: str, depth: int = 0) -> Optional[str]:
        """The file that defines the class `name` that `module` offers (following the files that only re-export it)."""
        path = self._modules.get(module)
        if path is None or depth > 3:
            return None
        for node in self._described_definitions(path):
            if node.name == name:
                return path
        for local_name, (source_module, original_name) in self._imports_of(path).items():
            if local_name == name:
                return self._defining_file(source_module, original_name, depth + 1)
        return None

    # -- who uses each class --------------------------------------------------------------------------------------------------------------

    @staticmethod
    def _user_label(path: str, node: ast.AST) -> str:
        if isinstance(node, ast.ClassDef):
            return f"`{node.name}`"
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return f"`{node.name}()`"
        return f"`{os.path.basename(path)[:-3]}`"

    def _users(self) -> Dict[Tuple[str, str], Dict[str, Set[Tuple[str, str]]]]:
        """(file of the class, class name) -> {"production": {(path, label)}, "tests": {(path, label)}}."""
        users: Dict[Tuple[str, str], Dict[str, Set[Tuple[str, str]]]] = {}
        for path in self._trees:
            if path.startswith(TEST_FOLDER + "/"):
                kind = "tests"
            else:
                kind = "production"
            bindings = self._imports_of(path)
            local_classes = {node.name for node in self._described_definitions(path)}
            wanted: Dict[str, Tuple[str, str]] = {}
            for local_name, (module, original_name) in bindings.items():
                defining_file = self._defining_file(module, original_name)
                if defining_file is not None and defining_file != path:
                    wanted[local_name] = (defining_file, original_name)
            for class_name in local_classes:
                wanted[class_name] = (path, class_name)
            if not wanted:
                continue
            for top_node in self._trees[path].body:
                if isinstance(top_node, (ast.Import, ast.ImportFrom)):
                    continue
                names_in_node = {inner.id for inner in ast.walk(top_node) if isinstance(
                    inner,
                    ast.Name,
                )}
                for local_name in names_in_node:
                    if local_name not in wanted:
                        continue
                    target = wanted[local_name]
                    if target == (path, getattr(top_node, "name", "")):
                        continue
                    entry = users.setdefault(
                        target,
                        {"production": set(), "tests": set()},
                    )
                    entry[kind].add((path, self._user_label(path, top_node)))
        return users

    # -- the text of the comment ----------------------------------------------------------------------------------------------------------

    @staticmethod
    def _first_sentence(class_node: ast.AST) -> str:
        docstring = ast.get_docstring(class_node) or ""
        text = re.sub(r"\s+", " ", docstring).strip()
        if not text:
            return ""
        end = re.search(r"\.(\s|$)", text)
        sentence = text[:end.start()] if end else text
        if sentence.startswith("schema: "):
            schema_name = sentence[len("schema: "):]
            if schema_name.startswith("$defs/"):
                return f"the `{schema_name[len('$defs/'):]}` definition of the answer schema the models write"
            return f"the field `{schema_name}` of the answer schema the models write"
        if len(sentence) > SENTENCE_LIMIT:
            sentence = sentence[:SENTENCE_LIMIT].rsplit(" ", 1)[0] + " ..."
        return sentence

    @staticmethod
    def _wrap(text: str) -> List[str]:
        return textwrap.wrap(
            text,
            width=LINE_WIDTH,
            initial_indent="# ",
            subsequent_indent="# ",
            break_long_words=False,
            break_on_hyphens=False,
        )

    def comment_for(self, path: str, class_node: ast.AST, users: Dict[str, Set[Tuple[str, str]]]) -> List[str]:
        production = sorted(users["production"])
        labels: List[str] = []
        for _, label in production:
            if label not in labels:
                labels.append(label)
        paths: List[str] = []
        for user_path, _ in production:
            if user_path not in paths:
                paths.append(user_path)

        if labels:
            shown = ", ".join(labels[:MAXIMUM_USERS_LISTED])
            hidden = len(labels) - MAXIMUM_USERS_LISTED
            used_by = f"Used by: {shown}"
            if hidden > 0:
                used_by += f" and {hidden} more"
        else:
            used_by = "Used by: no other production code"
        if users["tests"]:
            if labels:
                used_by += "; the tests also use it"
            else:
                used_by += "; only the tests use it"
        used_by += "."

        if paths:
            shown_paths = ", ".join(paths[:MAXIMUM_PATHS_LISTED])
            hidden_paths = len(paths) - MAXIMUM_PATHS_LISTED
            path_line = "Path: " + shown_paths
            if hidden_paths > 0:
                path_line += f" and {hidden_paths} more files"
        else:
            path_line = f"Path: {path} (defined here, not used by another file)"

        sentence = self._first_sentence(class_node) or CLASSES_WITHOUT_A_DOCSTRING.get(
            class_node.name,
            "",
        )
        if not sentence:
            used_for = "Used for: (no docstring: add one)."
        elif sentence.endswith("..."):
            used_for = f"Used for: {sentence}"
        else:
            used_for = f"Used for: {sentence}."

        lines: List[str] = []
        for text in (used_by, path_line, used_for):
            lines.extend(self._wrap(text))
        return lines

    # -- writing --------------------------------------------------------------------------------------------------------------------------

    @staticmethod
    def _first_line_of_class(class_node: ast.AST) -> int:
        """0-based index of the first line of the definition: the first decorator, or the `class` or `def` line."""
        first = class_node.lineno
        for decorator in class_node.decorator_list:
            first = min(first, decorator.lineno)
        return first - 1

    def new_text(self, path: str, users: Dict[Tuple[str, str], Dict[str, Set[Tuple[str, str]]]]) -> str:
        source = self._sources[path]
        lines = source.split("\n")
        classes = sorted(
            self._described_definitions(path),
            key=self._first_line_of_class,
            reverse=True,
        )
        empty = {"production": set(), "tests": set()}
        for class_node in classes:
            first = self._first_line_of_class(class_node)
            block_start = first
            while block_start > 0 and lines[block_start - 1].startswith("#"):
                block_start -= 1
            existing_start = None
            for index in range(block_start, first):
                if lines[index].startswith(FIRST_LINE_START):
                    existing_start = index
            insert_at = first
            if existing_start is not None:
                del lines[existing_start:first]
                insert_at = existing_start
            comment = self.comment_for(
                path,
                class_node,
                users.get((path, class_node.name), empty),
            )
            lines[insert_at:insert_at] = comment
        return "\n".join(lines)

    def plan(self) -> Dict[str, str]:
        """path -> the text the file should have, for the files that change."""
        users = self._users()
        changes: Dict[str, str] = {}
        for path in self._trees:
            if path.startswith(TEST_FOLDER + "/") or not self._described_definitions(path):
                continue
            new_source = self.new_text(path, users)
            if new_source != self._sources[path]:
                changes[path] = new_source
        return changes

    def differs(self) -> List[str]:
        return sorted(self.plan())

    def write(self) -> List[str]:
        changes = self.plan()
        for path, new_source in changes.items():
            full = os.path.join(self.root, path)
            with open(full, encoding="utf-8", newline="") as handle:
                uses_windows_endings = "\r\n" in handle.read()
            if uses_windows_endings:
                text = new_source.replace("\n", "\r\n")
            else:
                text = new_source
            with open(full, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
        return sorted(changes)


def main(arguments: List[str]) -> int:
    if "--help" in arguments or "-h" in arguments:
        print(__doc__.strip())
        return 0
    describer = DescribeClassUsage()
    if "--write" in arguments:
        written = describer.write()
        print(f"written: {len(written)} file(s)")
        return 0
    different = describer.differs()
    for path in different:
        print(f"differs: {path}")
    print(f"{len(different)} file(s) differ; run with --write")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
