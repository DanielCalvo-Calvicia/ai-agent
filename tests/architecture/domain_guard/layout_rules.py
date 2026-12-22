"""The rules of the domain layout, shared by the four guard tests of T-09.2.

The layout is `docs/tasks/T-09_domain-base-objects/domain-layout.md`; this file is its executable form: the table of layers,
the shape of every folder, the schema mapping and the purity rules.

Every `*_violations` function takes a `DomainTree`: the files of `domain/` as text, in memory. `DomainTree.load` reads the real
folder once; the tests build small trees by hand (`tests/domain/tree_builder.py`), so each rule is tried on code that breaks it
without touching the disk. Nothing here imports or runs the code it checks: the files are read as text and parsed with `ast`.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from tests.support.flat_resources import RESOURCES_VIEW

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DOMAIN = PROJECT_ROOT / "domain"
SCHEMA_FILE = RESOURCES_VIEW / "schema" / "response" / "general" / "full.schema.json"


# ---------------------------------------------------------------------------------------------------------------------
# The files of the domain, in memory
# ---------------------------------------------------------------------------------------------------------------------
def _join(folder: str, name: str) -> str:
    return f"{folder}/{name}" if folder else name


class DomainTree:
    """The files of `domain/` as {path relative to domain/, with '/': text}. Folders are the prefixes of the paths; the root is ''."""

    files: Dict[str, str]

    def __init__(self, files: Dict[str, str]):
        self.files: Dict[str, str] = dict(files)

    @classmethod
    def load(cls, domain_dir: Path) -> "DomainTree":
        files: Dict[str, str] = {}
        if domain_dir.is_dir():
            for path in sorted(domain_dir.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                    rel = path.relative_to(domain_dir).as_posix()
                    if path.suffix == ".py":
                        files[rel] = path.read_text(encoding="utf-8")
                    else:
                        files[rel] = ""
        return cls(files)

    @property
    def dirs(self) -> Set[str]:
        found: Set[str] = set()
        for rel in self.files:
            parts = rel.split("/")[:-1]
            for depth in range(
                1,
                len(parts) + 1,
            ):
                found.add("/".join(parts[:depth]))
        return found

    def is_empty(self) -> bool:
        return not self.files

    def is_file(self, rel: str) -> bool:
        return rel in self.files

    def is_dir(self, rel: str) -> bool:
        return rel in self.dirs

    def entries(self, folder: str) -> List[str]:
        prefix = f"{folder}/" if folder else ""
        names = set()
        for rel in self.files:
            if rel.startswith(prefix):
                names.add(rel[len(prefix):].split("/")[0])
        return sorted(names)

    def subdirs(self, folder: str) -> List[str]:
        return [name for name in self.entries(folder) if self.is_dir(_join(folder, name))]

    def subfiles(self, folder: str) -> List[str]:
        return [name for name in self.entries(folder) if self.is_file(_join(folder, name))]

    def py_files(self) -> List[str]:
        return sorted(rel for rel in self.files if rel.endswith(".py"))

    def text(self, rel: str) -> str:
        return self.files[rel]


LOGICAL_RENAMES = (
    ("base_objects/session_objects/flow_run/", "base_objects/flow/"),
    ("base_objects/session_objects/", "base_objects/"),
    ("base_objects/default_response/", "base_objects/llm/response/"),
)   # the folders of the new layout (T-12) and the folders of the T-09 layout they came from


FOLDERS_OF_THE_NEW_LAYOUT_ONLY = (
    "base_objects/settings/",
    "base_objects/profile_access/",
    "base_objects/tool_call/",
    "base_objects/selection/",
)   # objects with no folder in the T-09 layout: their files map to their old folders, their `__init__.py` files have no counterpart


def logical_path_of(new_path: str, new_to_old: Dict[str, str]) -> str:
    """The path (relative to `domain/`) a file of `engine/domain` or `session_runtime/domain` has in the T-09 layout these guard tests describe.

    A file that moved has its old path in `docs/tasks/T-12_three-module-layout/old-to-new.md`; a file the table does not know (an `__init__.py`, or an object that came
    from `application/`) gets the path of its new folder with the renamed folders put back.
    """
    old_path = new_to_old.get(new_path)
    if old_path is not None and old_path.startswith("domain/"):
        return old_path[len("domain/"):]
    inside = new_path.split("/domain/", 1)[1]
    for prefix, replacement in LOGICAL_RENAMES:
        if inside.startswith(prefix):
            return replacement + inside[len(prefix):]
    return inside


def real_tree() -> DomainTree:
    """The domain as the T-09 layout names it, wherever its files are during the move of T-12.

    The files still in `domain/` and the ones already in `engine/domain` and `session_runtime/domain` are read as one tree, so the layers, the shape, the purity and the
    schema rules keep checking the same layout until T-12.21 replaces them with the rules of the new one. When the same `__init__.py` is made of two (a package that
    split), their texts are joined.
    """
    from tests.architecture.layout_rules import table_pairs

    files = dict(DomainTree.load(DOMAIN).files)
    new_to_old = {new_path: old_path for old_path, new_path in table_pairs(PROJECT_ROOT)}
    for module in ("engine", "session_runtime"):
        module_root = PROJECT_ROOT / module / "domain"
        if not module_root.is_dir():
            continue
        for path in sorted(module_root.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            relative_path = path.relative_to(PROJECT_ROOT).as_posix()
            logical = logical_path_of(relative_path, new_to_old)
            text = ""
            if path.suffix == ".py":
                text = path.read_text(encoding="utf-8")
            if logical in files and files[logical].strip() and text.strip():
                files[logical] = files[logical].rstrip("\n") + "\n" + text
            elif text.strip() or logical not in files:
                files[logical] = text
    for folder in FOLDERS_OF_THE_NEW_LAYOUT_ONLY:
        for path in [path for path in files if path.startswith(folder) and path.endswith("__init__.py")]:
            del files[path]
    return DomainTree(files)


# ---------------------------------------------------------------------------------------------------------------------
# The layers (domain-layout.md). A node is a base object, or one of the three parts of `llm`. A node may import only the
# ones of ALLOWED_IMPORTS: always from a lower layer, so the table cannot hold a cycle (a test checks it).
# ---------------------------------------------------------------------------------------------------------------------
LAYER: Dict[str, int] = {
    "_shared": 0,
    "pack": 1,
    "llm/_shared": 1,
    "prompt": 1,
    "movement": 1,
    "user": 1,
    "llm/request": 2,
    "llm/response": 2,
    "model_set": 3,
    "mcp": 3,
    "step": 4,
    "flow": 5,
    "profile": 6,
    "agent_configuration": 7,
    "session": 7,
}
_LLM = {"llm/_shared", "llm/request", "llm/response"}
ALLOWED_IMPORTS: Dict[str, Set[str]] = {
    "_shared": set(),
    "pack": {"_shared"},
    "llm/_shared": {"_shared"},
    "prompt": {"_shared"},
    "movement": {"_shared"},
    "user": {"_shared"},
    "llm/request": {"llm/_shared", "_shared"},
    "llm/response": {"llm/_shared", "_shared"},
    "model_set": {"llm/_shared", "_shared"},
    "mcp": _LLM | {"_shared"},
    "step": {"prompt", "model_set", "mcp", "llm/_shared", "_shared"},
    "flow": {"step", "mcp", "model_set", "movement", "_shared"} | _LLM,
    "profile": {"flow", "step", "prompt", "model_set", "mcp", "pack", "_shared"},
    "agent_configuration": {"profile", "flow", "step", "prompt", "model_set", "pack", "_shared"},
    "session": {"user", "profile", "flow", "mcp", "movement", "_shared"} | _LLM,
}
LLM_PARTS = ("_shared", "request", "response")

# ---------------------------------------------------------------------------------------------------------------------
# The shape
# ---------------------------------------------------------------------------------------------------------------------
BASE_OBJECTS = {
    "pack",
    "_shared",
    "user",
    "prompt",
    "movement",
    "model_set",
    "mcp",
    "step",
    "flow",
    "profile",
    "session",
    "agent_configuration",
}
REQUIRED_SECTIONS = ("value_objects",)                  # always there, even empty; `entities/`, `helpers/` and `errors/` exist only when the object has something for them
OPTIONAL_SECTIONS = ("entities", "helpers", "errors")
NAME_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
FORBIDDEN_FILE_STEMS = {"id", "type", "domain", "error", "field", "status", "output", "description"}
# Files allowed to hold more than one public class (path relative to `domain/`).
MULTI_CLASS_FILES = {"base_objects/llm/_shared/value_objects/known_models.py"}

# ---------------------------------------------------------------------------------------------------------------------
# The purity
# ---------------------------------------------------------------------------------------------------------------------
FORBIDDEN_IMPORT_ROOTS = {
    "application",
    "infrastructure",
    "composition_root",
    "old",
    "shared_logging",
    "logging",
    "os",
    "pathlib",
    "time",
    "random",
    "requests",
    "httpx",
    "aiohttp",
    "urllib",
    "http",
    "socket",
    "subprocess",
    "shutil",
}
FORBIDDEN_CALLS = {"open", "print", "input", "exec", "eval"}
FORBIDDEN_ATTRIBUTES = {
    "sleep",
    "environ",
    "getenv",
    "read_text",
    "write_text",
    "read_bytes",
    "write_bytes",
}
# (file relative to `domain/`, imported module): a rule that needs randomness takes the generator as an argument and may
# name `random.Random` as a type. Each file is named here on purpose.
PURITY_EXCEPTIONS = {("operations/gesture/build_gesture.py", "random")}


def _parse(text: str, out: List[str], rel: str) -> Optional[ast.AST]:
    try:
        return ast.parse(text)
    except SyntaxError as error:
        out.append(f"{rel}: cannot be parsed ({error.msg}, line {error.lineno})")
        return None


def public_classes(tree: ast.AST) -> List[str]:
    names = []
    body = getattr(
        tree,
        "body",
        [],
    )
    for node in body:
        if isinstance(
            node,
            ast.ClassDef,
        ) and not node.name.startswith("_"):
            names.append(node.name)
    return names


# ---------------------------------------------------------------------------------------------------------------------
# Layers
# ---------------------------------------------------------------------------------------------------------------------
def node_of_file(rel: str) -> str:
    """The layer node of a file (path relative to `domain/`): `flow`, `llm/request`, `operations/failure`..."""
    parts = rel.split("/")
    if parts[0] == "base_objects" and len(parts) > 1:
        rest = parts[1:]
        if len(rest) == 1:
            return "base_objects"
        if rest[0] == "llm":
            if len(rest) > 2 and rest[1] in LLM_PARTS:
                return f"llm/{rest[1]}"
            return "llm"
        return rest[0]
    if parts[0] == "operations":
        if len(parts) > 2:
            return f"operations/{parts[1]}"
        return "operations/"
    return parts[0]


def imported_modules(source: str, package: str) -> List[str]:
    """Every module a file imports, as an absolute dotted name. `from domain.base_objects import profile` gives
    `domain.base_objects.profile`; a relative import is resolved against the package of the file."""
    found: List[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[:len(base) - (node.level - 1)]
                module = ".".join(base + (node.module.split(".") if node.module else []))
            else:
                module = node.module or ""
            if module in (
                "domain",
                "domain.base_objects",
                "domain.operations",
            ) or (not node.module and node.level):
                found += [f"{module}.{alias.name}" for alias in node.names]
            else:
                found.append(module)
    return found


def classify(dotted: str) -> Tuple[str, str]:
    """('base', node) for a base object, ('operations', sub), ('domain', other) for any other part of `domain`,
    ('external', root) for anything else."""
    parts = dotted.split(".")
    if parts[0] != "domain":
        return "external", parts[0]
    if len(parts) == 1:
        return "domain", ""
    if parts[1] == "base_objects":
        if len(parts) == 2:
            return "base", ""
        rest = parts[2:]
        if rest[0] == "llm":
            if len(rest) > 1 and rest[1] in LLM_PARTS:
                return "base", f"llm/{rest[1]}"
            return "base", "llm"
        return "base", rest[0]
    if parts[1] == "operations":
        if len(parts) > 2:
            return "operations", parts[2]
        return "operations", ""
    return "domain", parts[1]


def layer_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        node = node_of_file(rel)
        if node in ("base_objects", "operations/") or rel == "__init__.py":
            continue                       # the __init__.py of the three top folders re-export nothing
        is_operations = node.startswith("operations/")
        if not is_operations and node not in ALLOWED_IMPORTS and node != "llm":
            out.append(f"{rel}: {node} is not a base object of the layout")
            continue
        package = ".".join(["domain"] + rel.split("/")[:-1])
        try:
            modules = imported_modules(
                tree.text(rel),
                package,
            )
        except SyntaxError as error:
            out.append(f"{rel}: cannot be parsed ({error.msg}, line {error.lineno})")
            continue
        for module in modules:
            kind, target = classify(module)
            if kind == "external":
                continue
            if kind == "domain":
                out.append(f"{rel}: imports {module}, which is not part of the layout (only base_objects and operations)")
            elif kind == "operations":
                if not is_operations:
                    out.append(f"{rel}: {node} must not import operations ({module}); nothing imports operations")
                elif target != node.split("/", 1)[1]:
                    out.append(f"{rel}: an operation must not import another operations folder ({module})")
            else:  # a base object
                if target in (
                    "",
                    "llm",
                ) and not (node == "llm" or node.startswith("llm/") and target == "llm"):
                    out.append(f"{rel}: imports {module}; import a concrete base object")
                elif target not in ALLOWED_IMPORTS and target != "llm":
                    out.append(f"{rel}: imports {module}, which is not a base object of the layout")
                elif not is_operations and target != node and target not in ALLOWED_IMPORTS.get(
                    node,
                    set(),
                ):
                    allowed = ", ".join(sorted(ALLOWED_IMPORTS.get(
                        node,
                        set(),
                    ))) or "nothing"
                    out.append(f"{rel}: {node} must not import {target} ({module}); it may import {allowed}")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Shape
# ---------------------------------------------------------------------------------------------------------------------
def _reexports(text: str, root: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level >= 1 and node.module == root:
                return True
            if node.level == 0 and node.module and node.module.split(".")[-1] == root:
                return True
            if node.level >= 1 and not node.module and any(alias.name == root for alias in node.names):
                return True
    return False


def _check_classes(tree: DomainTree, rel: str, out: List[str], need_one: bool = False) -> None:
    parsed = _parse(
        tree.text(rel),
        out,
        rel,
    )
    if parsed is None:
        return
    classes = public_classes(parsed)
    if need_one and not classes:
        out.append(f"{rel}: the root file defines no public class")
    if len(classes) > 1 and rel not in MULTI_CLASS_FILES:
        out.append(f"{rel}: more than one public class ({', '.join(classes)}); one class per file")


def _check_section(tree: DomainTree, folder: str, out: List[str]) -> None:
    for sub in tree.subdirs(folder):
        out.append(f"{_join(folder, sub)}/: sections hold only .py files, not folders")
    for name in tree.subfiles(folder):
        rel = _join(folder, name)
        if not name.endswith(".py"):
            out.append(f"{rel}: sections hold only .py files")
        elif name != "__init__.py" and folder.rsplit("/", 1)[-1] != "helpers":
            _check_classes(tree, rel, out)


def _check_object(tree: DomainTree, folder: str, out: List[str], *, root: Optional[str], required: Tuple[str, ...],
                  optional: Tuple[str, ...], nested: bool) -> None:
    for name in tree.subfiles(folder):
        if name == "__init__.py":
            continue
        if root is None or name != f"{root}.py":
            if root:
                wanted = f"its root file ({root}.py)"
            else:
                wanted = "nothing (this folder has no root file)"
            out.append(f"{_join(folder, name)}: a file at the level of the object must be {wanted}")
    if root is not None:
        root_rel = _join(folder, f"{root}.py")
        if not tree.is_file(root_rel):
            out.append(f"{folder}/: the root file {root}.py is missing")
        else:
            _check_classes(tree, root_rel, out, need_one=True)
            init = _join(folder, "__init__.py")
            if tree.is_file(init) and not _reexports(
                tree.text(init),
                root,
            ):
                out.append(f"{folder}/__init__.py: does not re-export the root file ({root}.py)")
    names = set(tree.subdirs(folder))
    for section in required:
        if section not in names:
            out.append(f"{folder}/: {section}/ is missing (it must exist, even empty)")
    for sub in tree.subdirs(folder):
        sub_rel = _join(folder, sub)
        if sub in required or sub in optional:
            _check_section(tree, sub_rel, out)
        elif nested:
            _check_object(
                tree,
                sub_rel,
                out,
                root=sub,
                required=("value_objects",),
                optional=(),
                nested=False,
            )
        else:
            out.append(f"{sub_rel}/: not allowed here (a base object holds only "
                       f"{', '.join(REQUIRED_SECTIONS + OPTIONAL_SECTIONS)})")


def _check_llm(tree: DomainTree, folder: str, out: List[str]) -> None:
    for name in tree.subfiles(folder):
        if name != "__init__.py":
            out.append(f"{_join(folder, name)}: llm/ is only a container of {', '.join(LLM_PARTS)}")
    for sub in tree.subdirs(folder):
        sub_rel = _join(folder, sub)
        if sub not in LLM_PARTS:
            out.append(f"{sub_rel}/: not one of {', '.join(LLM_PARTS)}")
        elif sub == "_shared":
            _check_object(
                tree,
                sub_rel,
                out,
                root=None,
                required=REQUIRED_SECTIONS,
                optional=("entities",),
                nested=True,
            )
        else:
            _check_object(
                tree,
                sub_rel,
                out,
                root=sub,
                required=(),
                optional=("helpers",),
                nested=True,
            )


def shape_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    if tree.is_empty():
        return out
    for folder in [""] + sorted(tree.dirs):
        name = folder.rsplit("/", 1)[-1]
        label = folder or "."
        if folder and not NAME_RE.match(name):
            out.append(f"{label}/: not a valid package name (lower-case letters, digits and underscores)")
        if not tree.is_file(_join(folder, "__init__.py")):
            out.append(f"{label}/: no __init__.py")
    for rel in tree.py_files():
        name = rel.rsplit("/", 1)[-1]
        stem = name[:-3]
        if name != "__init__.py" and not NAME_RE.match(stem):
            out.append(f"{rel}: not a valid module name")
        if stem in FORBIDDEN_FILE_STEMS:
            out.append(f"{rel}: the name shadows a Python name or is too generic; use the names of T-09.4")
    for name in tree.entries(""):
        if name not in ("__init__.py", "base_objects", "operations"):
            out.append(f"{name}: only base_objects/ and operations/ may be in domain/")

    if tree.is_dir("base_objects"):
        for name in tree.entries("base_objects"):
            rel = _join("base_objects", name)
            if tree.is_file(rel):
                if name != "__init__.py":
                    out.append(f"{rel}: only object folders may be in base_objects/")
            elif name == "llm":
                _check_llm(tree, rel, out)
            elif name == "_shared":
                _check_object(
                    tree,
                    rel,
                    out,
                    root=None,
                    required=REQUIRED_SECTIONS,
                    optional=("entities", "errors"),
                    nested=False,
                )
            elif name in BASE_OBJECTS:
                _check_object(
                    tree,
                    rel,
                    out,
                    root=name,
                    required=REQUIRED_SECTIONS,
                    optional=OPTIONAL_SECTIONS,
                    nested=False,
                )
            else:
                out.append(f"{rel}/: not a base object of the layout")

    if tree.is_dir("operations"):
        for name in tree.entries("operations"):
            rel = _join("operations", name)
            if tree.is_file(rel) and name != "__init__.py":
                out.append(f"{rel}: operations/ holds folders, one per purpose")
            elif tree.is_dir(rel):
                _check_section(tree, rel, out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Schema (schema/response/general/full.schema.json)
# ---------------------------------------------------------------------------------------------------------------------
# object folder (relative to base_objects/) -> where the object is in the schema
SCHEMA_OBJECTS: Dict[str, Tuple[str, str]] = {
    "llm/_shared/intent": ("properties", "intent"),
    "llm/response/user_goal": ("properties", "user_goal"),
    "llm/response/task_category": ("properties", "task_category"),
    "llm/response/action": ("$defs", "action"),
    "llm/response/missing_information": ("properties", "missing_information"),
    "llm/response/constraints": ("properties", "constraints"),
    "llm/response/safety_and_validation": ("properties", "safety_and_validation"),
    "llm/response/next_step": ("properties", "next_step"),
    "llm/response/mcp_routing": ("properties", "mcp_routing"),
}
# (object, property) -> the file name, when it is not the property name (T-09.4)
RENAMES: Dict[Tuple[str, str], str] = {
    ("intent", "primary"): "primary_intent",
    ("intent", "secondary"): "secondary_intents",
    ("task_category", "domain"): "task_domain",
    ("task_category", "type"): "task_type",
    ("task_category", "complexity"): "task_complexity",
    ("action", "id"): "action_id",
    ("action", "description"): "action_description",
    ("action", "output"): "action_output",
    ("action", "error"): "action_error",
    ("missing_information", "field"): "missing_field",
    ("constraints", "format"): "output_format",
    ("next_step", "status"): "next_step_status",
}
# An object property that has properties of its own: the files of those parts (mcp_context is flat, Q12-9)
NESTED: Dict[Tuple[str, str], Dict[str, str]] = {
    (
        "action",
        "mcp_context",
    ): {
        "server_id": "mcp_server_id",
        "tool_name": "mcp_tool_name",
        "parameters": "mcp_parameters",
    },
}
# A property that is a field of the root class and has no file of its own: `subactions` is a list of Action
NO_FILE = {("action", "subactions")}
# The properties of the root of the schema: one per object above, except `actions`, a list of Action held by Response
KNOWN_ROOT_PROPERTIES = {
    "intent",
    "user_goal",
    "task_category",
    "actions",
    "missing_information",
    "constraints",
    "safety_and_validation",
    "next_step",
    "mcp_routing",
}


def expected_value_objects(schema: dict) -> Dict[str, Set[str]]:
    """object folder -> the file names (without .py) its value_objects/ must hold, taken from the schema."""
    expected: Dict[str, Set[str]] = {}
    for folder, (section, key) in SCHEMA_OBJECTS.items():
        object_name = folder.rsplit("/", 1)[1]
        node = schema[section][key]
        if node.get("type") == "array":
            node = node["items"]
        names: Set[str] = set()
        for prop, spec in node["properties"].items():
            if (object_name, prop) in NO_FILE:
                continue
            names.add(RENAMES.get((object_name, prop), prop))
            if spec.get("type") == "object" and spec.get("properties"):
                nested = NESTED.get((object_name, prop))
                if nested is None:
                    raise AssertionError(f"{object_name}.{prop} is an object with properties of its own and has no entry in NESTED")
                for sub in spec["properties"]:
                    if sub not in nested:
                        raise AssertionError(f"{obj}.{prop}.{sub} has no file name in NESTED")
                    names.add(nested[sub])
        expected[folder] = names
    return expected


def root_property_violations(schema: dict) -> List[str]:
    found = set(schema["properties"])
    out = []
    if found - KNOWN_ROOT_PROPERTIES:
        out.append(f"the schema has new root properties {sorted(found - KNOWN_ROOT_PROPERTIES)}: give them an object folder and a row in SCHEMA_OBJECTS")
    if KNOWN_ROOT_PROPERTIES - found:
        out.append(f"the schema no longer has the root properties {sorted(KNOWN_ROOT_PROPERTIES - found)}: update the layout and SCHEMA_OBJECTS")
    return out


def schema_violations(tree: DomainTree, schema: dict) -> List[str]:
    out: List[str] = []
    for folder, names in expected_value_objects(schema).items():
        obj_dir = _join("base_objects", folder)
        if not tree.is_dir(obj_dir):
            continue           # the object is not written yet
        values = _join(obj_dir, "value_objects")
        if not tree.is_dir(values):
            out.append(f"{values}/: missing")
            continue
        actual = set()
        for name in tree.subfiles(values):
            if name.endswith(".py") and name != "__init__.py":
                actual.add(name[:-3])
        if names - actual:
            out.append(f"{values}/: no file for {sorted(names - actual)} (a schema property)")
        if actual - names:
            out.append(f"{values}/: {sorted(actual - names)} are not properties of the schema")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Purity
# ---------------------------------------------------------------------------------------------------------------------
def purity_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        parsed = _parse(
            tree.text(rel),
            out,
            rel,
        )
        if parsed is None:
            continue
        for node in ast.walk(parsed):
            roots: List[str] = []
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                roots = [node.module.split(".")[0]]
            for root in roots:
                if root in FORBIDDEN_IMPORT_ROOTS and (rel, root) not in PURITY_EXCEPTIONS:
                    out.append(f"{rel}: imports {root}; the domain has no I/O, no environment, no logging and no clock")
            if isinstance(
                node,
                ast.Call,
            ) and isinstance(
                node.func,
                ast.Name,
            ) and node.func.id in FORBIDDEN_CALLS:
                out.append(f"{rel}: calls {node.func.id}(); the domain does no I/O")
            if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
                out.append(f"{rel}: uses .{node.attr}; the domain does no I/O, no sleep and reads no variable")
    return out
