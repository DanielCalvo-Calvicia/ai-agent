"""The rules of the layout of `application/`, shared by the guard tests of T-10.2.

The layout is `docs/tasks/T-10_application-layer/application-layout.md`; this file is its executable form: the table of layers, the shape of every
folder, the ports, the purity and the log calls. It works as `tests/architecture/domain_guard/layout_rules.py` does: every `*_violations` function takes a tree (the
files as text, in memory) and returns the sentences of what is wrong; the real folder is read once, and the tests build small trees by hand to prove
that each rule finds what it must. Nothing here imports or runs the code it checks: the files are read as text and parsed with `ast`.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from tests.architecture.domain_guard.layout_rules import DomainTree, public_classes

PROJECT_ROOT = Path(__file__).resolve().parents[3]
APPLICATION = PROJECT_ROOT / "application"


LOGICAL_APPLICATION_RENAMES = (
    ("services/platform/", "engine/llm/"),
    ("runtime/settings/", "gateways/settings/"),
    ("runtime/configuration/", "engine/session/"),
    ("mappers/outbound/definitions/", "mappers/inbound/helpers/"),
    ("dtos/inbound/definitions/", "dtos/inbound/"),
    ("dtos/outbound/definitions/", "dtos/outbound/"),
    ("mappers/inbound/http_request_mapper.py", "mappers/inbound/helpers/http_request_mapper.py"),
    ("selector/configuration_selector.py", "engine/session/configuration_selector.py"),
    ("selector/helpers/pack_view.py", "mappers/inbound/helpers/pack_view.py"),
    ("dtos/outbound/configuration/", "dtos/outbound/"),
    ("mappers/outbound/configuration/", "mappers/inbound/helpers/"),
    ("dtos/inbound/configuration/", "dtos/inbound/"),
    ("dtos/outbound/platform/", "dtos/outbound/"),
    ("mappers/outbound/platform/", "mappers/inbound/helpers/"),
    ("dtos/inbound/platform/", "dtos/inbound/"),
    # it uses a mapper, which no unit of the gateways may (T-12.21 replaces this guard)
    ("services/tools/tools_service.py", "engine/assembly/tools_service.py"),
    ("dtos/inbound/configuration/", "dtos/inbound/"),
    ("dtos/inbound/model_call/", "dtos/inbound/"),
    ("dtos/inbound/trace/", "dtos/inbound/"),
    ("dtos/inbound/dashboard/", "dtos/inbound/"),
    ("dtos/inbound/tools/", "dtos/inbound/"),
    ("mappers/inbound/configuration/", "mappers/inbound/helpers/"),
    ("mappers/inbound/model_call/", "mappers/inbound/helpers/"),
    ("mappers/inbound/tools/", "mappers/inbound/helpers/"),
    ("mappers/outbound/tools/", "mappers/inbound/helpers/"),
    ("services/", "gateways/"),
    ("assembly/", "engine/assembly/"),
    ("runtime/model/", "gateways/model/"),
    ("runtime/tools/", "gateways/tools/"),
    ("runtime/", "engine/"),
    ("mappers/inbound/message/", "mappers/inbound/helpers/"),
    ("mappers/outbound/model/", "mappers/inbound/helpers/"),
    ("catalog/", "engine/assembly/"),
)   # <module>/application/<new> and the folder of the T-11 layout it came from (the longest first)
FOLDERS_OF_THE_NEW_LAYOUT_ONLY_APPLICATION: Tuple[str, ...] = (
    "selector/",
    "dtos/inbound/base/",
    "dtos/inbound/end_session/",
    "dtos/inbound/message/",
    "dtos/inbound/start_session/",
    "dtos/inbound/trace/",
    "dtos/inbound/dashboard/",
    "mappers/outbound/",
)   # folders with no counterpart in the T-11 layout: their files map to their old folders through the table, their `__init__.py` files do not
APPLICATION_MODULES = (
    "engine/application",
    "session_runtime/application",
    "client_connection/application",
)


def _logical_application_path(new_path: str, new_to_old: Dict[str, str]) -> Optional[str]:
    """The path relative to `application/` a file of the new modules had in the T-11 layout, or None when it was never part of `application/`."""
    old_path = new_to_old.get(new_path)
    if old_path is not None:
        if old_path.startswith("application/"):
            return old_path[len("application/"):]
        return None
    inside = new_path.split("/application/", 1)[1]
    for prefix, replacement in LOGICAL_APPLICATION_RENAMES:
        if inside.startswith(prefix):
            return replacement + inside[len(prefix):]
    return inside


def _old_names_back(text: str, names: Dict[str, str]) -> str:
    """The text with the new dotted module names put back to the T-11 names (longest first, never inside a longer name)."""
    if not names:
        return text
    longest_first = sorted(
        names,
        key=len,
        reverse=True,
    )
    pattern = re.compile(r"(?<![\w.])(?:" + "|".join(re.escape(name) for name in longest_first) + r")(?!\w)")

    def old_name(match: "re.Match[str]") -> str:
        return names[match.group(0)]

    return pattern.sub(old_name, text)


NEW_MODULES_IN_THE_OLD_LAYOUT = {
    "session_runtime.application.runtime.model.parsed_answer": "application.gateways.model.parsed_answer",
    "session_runtime.application.mappers.outbound.model.default_response_mapper": "application.mappers.inbound.helpers.default_response_mapper",
    "engine.application.mappers.outbound.model.provider_answer_mapper": "application.mappers.inbound.helpers.provider_answer_mapper",
    "engine.application.services.model.model_call_service": "application.gateways.model.model_call_service",
    "engine.application.services.model.model_call_failed": "application.gateways.model.model_call_failed",
    "engine.application.catalog.configuration_catalog": "application.engine.assembly.configuration_catalog",
    "engine.application.catalog.configuration_reloader": "application.engine.assembly.configuration_reloader",
    "engine.application.catalog.configuration_service": "application.engine.assembly.configuration_service",
    "engine.application.catalog.reload_outcome": "application.engine.assembly.reload_outcome",
    "engine.application.catalog.reload_status": "application.engine.assembly.reload_status",
    "engine.application.services.tools.tools_service": "application.engine.assembly.tools_service",
    "engine.application.services.platform.platform_service": "application.engine.llm.platform_service",
    "engine.application.mappers.inbound.configuration.configuration_mappers": "application.mappers.inbound.helpers.configuration_mappers",
    "engine.application.mappers.inbound.model_call.model_call_mappers": "application.mappers.inbound.helpers.model_call_mappers",
    "engine.application.mappers.inbound.tools.tool_mappers": "application.mappers.inbound.helpers.tool_mappers",
    "engine.application.mappers.outbound.tools.tool_answer_mapper": "application.mappers.inbound.helpers.tool_answer_mapper",
}   # T-12.12 to T-12.14: modules that were never in `application/`, with the name the T-11 layout would give them (T-12.21 replaces these guards)


RUNTIME_COPIES_OF_ENGINE_FILES = (
    "session_runtime/application/ports/outbound/",
    "session_runtime/application/dtos/outbound/",
)   # T-12.15: the runtime's own ports and DTOs have the names of the engine's, which the T-11 layout already holds once; they are not read twice (T-12.21 replaces this guard)


INFRASTRUCTURE_MODULES = (
    "engine/infrastructure",
    "client_connection/infrastructure",
)


def real_infrastructure_tree() -> DomainTree:
    """The adapters as the T-11 layout names them (`infrastructure/...`), wherever their files are during the move of T-12.

    A file that moved has its old path in the table (the message answer of the HTTP layer is now a mapper of `client_connection/application`); the new module names in
    its text are put back to the old ones, so the layer guards see the same imports they always saw.
    """
    from tests.architecture.layout_rules import table_pairs

    pairs = table_pairs(PROJECT_ROOT)
    names: Dict[str, str] = {}
    old_of_new: Dict[str, str] = {}
    for old_path, new_path in pairs:
        if old_path.startswith(("application/", "infrastructure/")) and old_path.endswith(".py"):
            names[new_path[: -len(".py")].replace(
                "/",
                ".",
            )] = old_path[: -len(".py")].replace(
                "/",
                ".",
            )
        if old_path.startswith("infrastructure/"):
            old_of_new[new_path] = old_path
    files: Dict[str, str] = {}
    for new_path, old_path in old_of_new.items():
        full = PROJECT_ROOT / new_path
        if full.is_file():
            files[old_path[len("infrastructure/"):]] = _old_names_back(
                full.read_text(encoding="utf-8"),
                names,
            )
    for module_root in INFRASTRUCTURE_MODULES:
        top = PROJECT_ROOT / module_root
        if not top.is_dir():
            continue
        for path in sorted(top.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            relative_path = path.relative_to(PROJECT_ROOT).as_posix()
            if relative_path in old_of_new:
                continue
            logical = relative_path.split("/infrastructure/", 1)[1]
            text = ""
            if path.suffix == ".py":
                text = _old_names_back(
                    path.read_text(encoding="utf-8"),
                    names,
                )
            if logical in files and files[logical].strip() and text.strip():
                files[logical] = files[logical].rstrip("\n") + "\n" + text
            elif text.strip() or logical not in files:
                files[logical] = text
    return DomainTree(files)


def real_tree() -> DomainTree:
    """The application as the T-11 layout names it, wherever its files are during the move of T-12.

    The files still in `application/` and the ones already in `engine/application`, `session_runtime/application` and `client_connection/application` are read as
    one tree: each moved file at its old path (the table `old-to-new.md` gives it) and with the new module names put back to the old ones in its text, so the guard
    tests that follow check the same layout until T-12.21 replaces them. When the same `__init__.py` is made of two (a package that split), their texts are joined.
    """
    from tests.architecture.layout_rules import table_pairs

    pairs = table_pairs(PROJECT_ROOT)
    new_to_old = {new_path: old_path for old_path, new_path in pairs}
    names: Dict[str, str] = dict(NEW_MODULES_IN_THE_OLD_LAYOUT)
    for old_path, new_path in pairs:
        if old_path.startswith("application/") and old_path.endswith(".py"):
            names[new_path[: -len(".py")].replace(
                "/",
                ".",
            )] = old_path[: -len(".py")].replace(
                "/",
                ".",
            )
    for module_root in APPLICATION_MODULES:
        top = PROJECT_ROOT / module_root
        if not top.is_dir():
            continue
        for path in sorted(top.rglob("*.py")):
            relative_path = path.relative_to(PROJECT_ROOT).as_posix()
            if relative_path in new_to_old or path.name == "__init__.py":
                continue
            logical = _logical_application_path(relative_path, new_to_old)
            if logical is not None:
                names[relative_path[: -len(".py")].replace(
                    "/",
                    ".",
                )] = "application." + logical[: -len(".py")].replace(
                    "/",
                    ".",
                )
    files: Dict[str, str] = {}
    for key, text in DomainTree.load(APPLICATION).files.items():
        files[key] = _old_names_back(text, names)
    for module_root in APPLICATION_MODULES:
        top = PROJECT_ROOT / module_root
        if not top.is_dir():
            continue
        for path in sorted(top.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            relative_path = path.relative_to(PROJECT_ROOT).as_posix()
            if relative_path.startswith(RUNTIME_COPIES_OF_ENGINE_FILES):
                continue
            logical = _logical_application_path(relative_path, new_to_old)
            if logical is None:
                continue
            text = ""
            if path.suffix == ".py":
                text = _old_names_back(
                    path.read_text(encoding="utf-8"),
                    names,
                )
            if logical in files and files[logical].strip() and text.strip():
                files[logical] = files[logical].rstrip("\n") + "\n" + text
            elif text.strip() or logical not in files:
                files[logical] = text
    for folder in FOLDERS_OF_THE_NEW_LAYOUT_ONLY_APPLICATION:
        for path in [path for path in files if path.startswith(folder) and path.endswith("__init__.py")]:
            del files[path]
    return DomainTree(files)


# ---------------------------------------------------------------------------------------------------------------------
# The layers (section 2 of the layout). A package may import only the ones of ALLOWED_IMPORTS: always from a lower layer.
# ---------------------------------------------------------------------------------------------------------------------
GROUPS = (
    "engine",
    "gateways",
)                # folders that hold units; every unit is `<group>/<name>`
LAYER: Dict[str, int] = {
    "dtos": 0,
    "ports": 1,
    "mappers": 2,
    "gateways/clock": 2,
    "gateways/files": 2,
    "gateways/settings": 2,
    "gateways/tools": 2,
    "gateways/usage": 2,
    "engine/messages": 2,
    "gateways/model": 3,
    "engine/metrics": 3,
    "engine/trace": 3,
    "engine/llm": 4,
    "engine/steps": 5,
    "engine/flow": 6,
    "engine/assembly": 6,
    "engine/profile": 7,
    "engine/session": 8,
    "engine/dashboard": 9,                # T-13.6: what the dashboard shows; it reads the sessions, the prompts and the configuration (ADR-023)
}
# `gateways/*` never imports `engine/*` (the outside is called through the gateways and knows nothing of the agent).
# `engine/*` may import `ports` as abstract types that are handed to it (a constructor argument); only `gateways/*` and `infrastructure/` use them to reach the outside.
ALLOWED_IMPORTS: Dict[str, Set[str]] = {
    "dtos": set(),
    "ports": {"dtos"},
    "mappers": {"dtos"},
    "gateways/clock": {"ports"},
    "gateways/files": {"ports", "dtos"},
    "gateways/settings": {"ports"},
    "gateways/tools": {"ports", "dtos"},
    "gateways/usage": {"ports", "dtos"},
    "engine/messages": {"dtos"},
    "gateways/model": {"gateways/settings", "mappers", "ports", "dtos"},
    "engine/metrics": {"gateways/usage", "gateways/settings", "ports", "dtos"},
    # T-13.3: the trace of a message (ADR-023)
    "engine/trace": {
        "gateways/tools",
        "ports",
        "dtos",
    },
    "engine/llm": {
        "engine/metrics",
        "engine/trace",
        "gateways/model",
        "gateways/clock",
        "gateways/files",
        "gateways/settings",
        "ports",
        "dtos",
    },
    "engine/steps": {
        "engine/llm",
        "engine/metrics",
        "engine/messages",
        "gateways/tools",
        "gateways/settings",
        "gateways/clock",
        "mappers",
        "ports",
        "dtos",
    },
    "engine/flow": {
        "engine/steps",
        "engine/llm",
        "engine/metrics",
        "engine/trace",
        "engine/messages",
        "gateways/tools",
        "gateways/model",
        "gateways/files",
        "gateways/settings",
        "gateways/clock",
        "ports",
        "dtos",
    },
    "engine/assembly": {
        "engine/steps",
        "engine/trace",
        "gateways/files",
        "mappers",
        "ports",
        "dtos",
    },
    "engine/profile": {
        "engine/flow",
        "engine/steps",
        "engine/llm",
        "engine/metrics",
        "engine/trace",
        "gateways/tools",
        "gateways/settings",
        "ports",
        "dtos",
    },
    "engine/session": {
        "engine/profile",
        "engine/flow",
        "engine/llm",
        "engine/metrics",
        "engine/trace",
        "engine/messages",
        "gateways/tools",
        "gateways/settings",
        "gateways/usage",
        "mappers",
        "ports",
        "dtos",
    },
    "engine/dashboard": {
        "engine/profile",
        "engine/flow",
        "engine/steps",
        "engine/llm",
        "engine/assembly",
        "engine/trace",
        "engine/metrics",
        "engine/messages",
        "gateways/model",
        "gateways/tools",
        "gateways/files",
        "gateways/settings",
        "gateways/clock",
        "mappers",
        "ports",
        "dtos",
    },
}
PACKAGES = tuple(LAYER)
TOP_LEVEL = ("dtos", "ports", "mappers", "engine", "gateways")

# ---------------------------------------------------------------------------------------------------------------------
# The shape
# ---------------------------------------------------------------------------------------------------------------------
# package -> the sub-folders it may have (a package not here has none)
SUBFOLDERS: Dict[str, Tuple[str, ...]] = {
    "dtos": ("inbound", "outbound"),
    "ports": ("inbound", "outbound"),
    "mappers": ("inbound",),
    "engine/assembly": ("helpers",),
    "engine/flow": ("helpers",),
    "engine/messages": ("helpers",),
    "engine/metrics": ("helpers",),
    "engine/trace": ("helpers",),
    "engine/dashboard": ("helpers",),
    "engine/llm": ("schemas",),
    "engine/steps": ("runtime_prompts", "code", "helpers"),
}
HELPERS_FOLDER = "helpers"                      # the modules that hold only functions are in a folder with this name: a reader knows they are not objects
# package/sub-folder -> the ending every file name must have
NAME_ENDINGS: Dict[str, str] = {"ports": "_port.py", "dtos/inbound": "_dto.py"}
NAME_RE = __import__("re").compile(r"^[a-z_][a-z0-9_]*$")
FORBIDDEN_FILE_STEMS = {
    "id",
    "type",
    "domain",
    "error",
    "field",
    "status",
    "output",
    "description",
    "utils",
    "util",
    "helpers",
    "common",
    "base",
    "manager",
    "misc",
    "tools_utils",
}
# Files that may hold more than one public class or none (path relative to `application/`): the re-exports and the two tables of names.
REEXPORT_FOLDER = "dtos/outbound"
NAME_TABLES = {"engine/steps/named_functions.py", "engine/steps/code/code_steps.py"}

# ---------------------------------------------------------------------------------------------------------------------
# The purity
# ---------------------------------------------------------------------------------------------------------------------
FORBIDDEN_IMPORT_ROOTS = {
    "infrastructure",
    "composition_root",
    "old",
    "logging",
    "os",
    "sys",
    "time",
    "datetime",
    "uuid",
    "random",
    "pathlib",
    "shutil",
    "subprocess",
    "socket",
    "http",
    "urllib",
    "requests",
    "httpx",
    "aiohttp",
    "ai_sdk",
    "mcp",
    "langfuse",
    "fastapi",
    "uvicorn",
    "dotenv",
    "anyio",
    "tempfile",
    "glob",
    "io",
    "ssl",
}
ALLOWED_THIRD_PARTY = {"domain", "application", "shared_logging"}
NEW_DOMAIN_ROOTS = (
    "engine",
    "session_runtime",
)     # T-12: the domain is `engine/domain` and `session_runtime/domain`; until T-12.7 these guards accept both names


def is_domain_module(module: str) -> bool:
    """Whether a dotted module name is a module of the domain (`domain.x`, `engine.domain.x` or `session_runtime.domain.x`)."""
    parts = module.split(".")
    if parts[0] == "domain":
        return True
    return parts[0] in NEW_DOMAIN_ROOTS and len(parts) > 1 and parts[1] == "domain"
FORBIDDEN_CALLS = {"open", "print", "input", "exec", "eval"}
# `sleep`, `read_text` and the like are NOT here: they are the names of the methods of the ports (`ClockPort.sleep`, `ResourcePort.read_text`); the modules that
# own them (`time`, `pathlib`, `os`) cannot be imported at all.
FORBIDDEN_ATTRIBUTES = {"environ", "getenv", "chdir"}
# (file relative to `application/`, imported module): each exception is named on purpose.
PURITY_EXCEPTIONS = {
    (
        "ports/outbound/random_port.py",
        "random",
    ),                       # to name the type `random.Random`
    ("ports/outbound/clock_port.py", "datetime"),                      # to name the type `datetime`
    ("ports/inbound/platform_port.py", "random"),
    ("ports/inbound/platform_port.py", "datetime"),
    (
        "engine/llm/platform_service.py",
        "random",
    ),             # the platform door names the types of the clock and of the random port
    ("engine/llm/platform_service.py", "datetime"),
    (
        "dtos/inbound/base_request_dto.py",
        "datetime",
    ),                  # field types of the request; the defaults call nothing
    ("dtos/inbound/base_request_dto.py", "uuid"),
}
PYDANTIC_FOLDER = "dtos/inbound"                                       # the only place that may import pydantic
STDLIB = set(sys.stdlib_module_names)

# ---------------------------------------------------------------------------------------------------------------------
# The log calls (constraint 5: no log line holds a tool argument, a tool answer, a token, an `inputs` value or the user's words)
# ---------------------------------------------------------------------------------------------------------------------
LOG_LEVELS = {"debug", "info", "warning", "error", "exception", "critical"}
LOGGER_NAMES = {"logger", "log", "_logger", "_log"}
ALLOWED_LOG_KEYS = {
    "profile",
    "flow",
    "step",
    "step_name",
    "model",
    "client",
    "profile_hash",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "cost_usd",
    "duration_ms",
    "attempt",
    "attempts",
    "error_type",
    "error_code",
    "reason",
    "tool_name",
    "server",
    "outcome",
    "session_id",
    "request_id",
    "pause_id",
    "version",
    "action_id",
    "phase_id",
    "cap",
    "count",
    "calls",
    "movements",
    "fallback_model",
    "chosen_model",
    "kind",
    "variable",
    "default",
    "limit",
    "index",
    "name",
    "status",
    "status_code",
    "file",
    "profiles",
    "flows",
    "step_defs",
    "model_sets",
    "profiles_ready",
}
FORBIDDEN_LOG_KEYS = {
    "token",
    "inputs",
    "input",
    "arguments",
    "args",
    "answer",
    "content",
    "message",
    "reply",
    "question",
    "email",
    "username",
    "text",
    "user_message",
    "password",
    "api_key",
    "key",
    "secret",
    "body",
    "prompt",
    "response",
    "output",
    "result",
}


# ---------------------------------------------------------------------------------------------------------------------
# Reading the files
# ---------------------------------------------------------------------------------------------------------------------
def _join(folder: str, name: str) -> str:
    return f"{folder}/{name}" if folder else name


def _parse(text: str, out: List[str], rel: str) -> Optional[ast.AST]:
    try:
        return ast.parse(text)
    except SyntaxError as error:
        out.append(f"{rel}: cannot be parsed ({error.msg}, line {error.lineno})")
        return None


def package_of(rel: str) -> str:
    """The first folder of a file (path relative to `application/`): `engine`, `ports`..."""
    return rel.split("/")[0]


def unit_of(parts: List[str]) -> str:
    """The unit of a path or dotted name split in parts (relative to `application/`): `engine/steps`, `gateways/model`, `ports`... A name directly inside a group is just the group."""
    if parts[0] in GROUPS:
        return "/".join(parts[:2]) if len(parts) > 1 else parts[0]
    return parts[0]


def imported_modules(source: str, package: str) -> List[str]:
    """Every module a file imports, as an absolute dotted name (a relative import is resolved against the package of the file)."""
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
                "application",
                "domain",
                "engine.domain",
                "session_runtime.domain",
            ) or (not node.module and node.level):
                found += [f"{module}.{alias.name}" for alias in node.names]
            else:
                found.append(module)
    return found


def _package_name(rel: str) -> str:
    return ".".join(["application"] + rel.split("/")[:-1])


# ---------------------------------------------------------------------------------------------------------------------
# Layers
# ---------------------------------------------------------------------------------------------------------------------
def layer_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        parts = rel.split("/")
        if len(parts) < 2 or (parts[0] in GROUPS and len(parts) < 3):
            continue                                   # the __init__.py of `application/` itself
        node = unit_of(parts[:-1])
        if node not in ALLOWED_IMPORTS:
            out.append(f"{rel}: {node} is not a unit of the layout")
            continue
        try:
            modules = imported_modules(
                tree.text(rel),
                _package_name(rel),
            )
        except SyntaxError as error:
            out.append(f"{rel}: cannot be parsed ({error.msg}, line {error.lineno})")
            continue
        for module in modules:
            parts = module.split(".")
            if parts[0] != "application":
                continue
            target = unit_of(parts[1:]) if len(parts) > 1 else ""
            if target not in LAYER:
                out.append(f"{rel}: imports {module}, which is not a unit of the layout")
            elif target != node and target not in ALLOWED_IMPORTS[node]:
                allowed = ", ".join(sorted(ALLOWED_IMPORTS[node])) or "nothing"
                out.append(f"{rel}: {node} must not import {target} ({module}); it may import {allowed}")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Shape
# ---------------------------------------------------------------------------------------------------------------------
def _helpers_violations(rel: str, parsed: ast.AST) -> List[str]:
    """A module that holds functions and no class is in a `helpers/` folder, and a `helpers/` folder holds no class: an object is a class, and the folder says which is which."""
    has_class = any(isinstance(
        node,
        ast.ClassDef,
    ) for node in parsed.body)  # type: ignore[attr-defined]
    has_function = any(isinstance(
        node,
        (ast.FunctionDef, ast.AsyncFunctionDef),
    ) for node in parsed.body)  # type: ignore[attr-defined]
    in_helpers = f"/{HELPERS_FOLDER}/" in f"/{rel}"
    if in_helpers and has_class:
        return [f"{rel}: a class is an object and does not belong in {HELPERS_FOLDER}/"]
    if has_function and not has_class and not in_helpers and not rel.startswith(REEXPORT_FOLDER + "/"):
        return [f"{rel}: a module of functions only goes in a {HELPERS_FOLDER}/ folder"]
    return []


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
    for name in tree.entries(""):
        if name != "__init__.py" and name not in TOP_LEVEL:
            out.append(f"{name}: not a folder of the layout ({', '.join(TOP_LEVEL)})")
    for group in GROUPS:
        if tree.is_dir(group):
            for name in tree.entries(group):
                if name != "__init__.py" and f"{group}/{name}" not in LAYER:
                    out.append(f"{group}/{name}: not a unit of the layout")
    for package in PACKAGES:
        if not tree.is_dir(package):
            out.append(f"{package}/: the package is missing")
    for package in PACKAGES:
        for sub in tree.subdirs(package):
            if sub not in SUBFOLDERS.get(package, ()):
                allowed = ", ".join(SUBFOLDERS.get(package, ())) or "no sub-folder"
                out.append(f"{package}/{sub}/: not allowed here ({package} has {allowed})")
    for rel in tree.py_files():
        name = rel.rsplit("/", 1)[-1]
        stem = name[:-3]
        if name == "__init__.py":
            continue
        if not NAME_RE.match(stem):
            out.append(f"{rel}: not a valid module name")
        if stem in FORBIDDEN_FILE_STEMS:
            out.append(f"{rel}: the name is too generic or shadows a Python name")
        if "/" not in rel or (package_of(rel) in GROUPS and rel.count("/") < 2):
            out.append(f"{rel}: a file must be inside a package")
        for folder, ending in NAME_ENDINGS.items():
            if rel.startswith(folder + "/") and not name.endswith(ending):
                out.append(f"{rel}: a file of {folder}/ is named *{ending}")
        if rel.startswith(REEXPORT_FOLDER + "/") or rel in NAME_TABLES:
            continue
        parsed = _parse(
            tree.text(rel),
            out,
            rel,
        )
        if parsed is None:
            continue
        classes = public_classes(parsed)
        if len(classes) > 1:
            out.append(f"{rel}: more than one public class ({', '.join(classes)}); one class per file")
        out.extend(_helpers_violations(rel, parsed))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Ports: abstract classes only
# ---------------------------------------------------------------------------------------------------------------------
def _simple_name_of(node: ast.AST) -> str:
    """The last name of an expression: `a.b` is `b`, `b` is `b`, anything else is empty."""
    if isinstance(node, ast.Attribute):
        return node.attr
    return getattr(node, "id", "")


def _decorator_names(function: ast.AST) -> Set[str]:
    names = set()
    for decorator in getattr(function, "decorator_list", []):
        node = decorator
        if isinstance(decorator, ast.Call):
            node = decorator.func
        names.add(_simple_name_of(node))
    return names


def _base_names(cls: ast.ClassDef) -> Set[str]:
    return {_simple_name_of(base) for base in cls.bases}


def port_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        if package_of(rel) != "ports" or rel.endswith("__init__.py") or "/" not in rel:
            continue
        parsed = _parse(
            tree.text(rel),
            out,
            rel,
        )
        if parsed is None:
            continue
        for node in parsed.body:                       # type: ignore[attr-defined]
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            if isinstance(
                node,
                ast.Expr,
            ) and isinstance(
                node.value,
                ast.Constant,
            ) and isinstance(
                node.value.value,
                str,
            ):
                continue                                # the docstring of the file
            if isinstance(node, ast.ClassDef):
                if "ABC" not in _base_names(node) and not any(base_name.endswith("Port") for base_name in _base_names(node)):
                    out.append(f"{rel}: {node.name} is not an abstract class (it must derive from ABC or another port)")
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if "abstractmethod" not in _decorator_names(member):
                            out.append(f"{rel}: {node.name}.{member.name} is not abstract; a port holds no behaviour")
                    elif isinstance(member, ast.Expr) and isinstance(member.value, ast.Constant):
                        continue
                    elif isinstance(member, ast.Pass):
                        continue
                    else:
                        out.append(f"{rel}: {node.name} holds something that is not an abstract method (line {member.lineno})")
                continue
            out.append(f"{rel}: a port file holds only classes; line {node.lineno} is a {type(node).__name__} (no function, no module-level state)")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Purity
# ---------------------------------------------------------------------------------------------------------------------
def purity_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        text = tree.text(rel)
        parsed = _parse(text, out, rel)
        if parsed is None:
            continue
        try:
            modules = imported_modules(
                text,
                _package_name(rel),
            )
        except SyntaxError:
            continue
        for module in modules:
            root = module.split(".")[0]
            if (rel, root) in PURITY_EXCEPTIONS:
                continue
            if root in FORBIDDEN_IMPORT_ROOTS:
                out.append(f"{rel}: imports {module}; the application reaches the outside only through a port")
            elif root == "pydantic":
                if not rel.startswith(PYDANTIC_FOLDER + "/"):
                    out.append(f"{rel}: imports {module}; pydantic is for {PYDANTIC_FOLDER}/ only")
            elif not is_domain_module(module) and root not in ALLOWED_THIRD_PARTY and root not in STDLIB and root != "__future__":
                out.append(f"{rel}: imports {module}, which is not the standard library, domain or shared_logging")
        for node in ast.walk(parsed):
            if isinstance(
                node,
                ast.Call,
            ) and isinstance(
                node.func,
                ast.Name,
            ) and node.func.id in FORBIDDEN_CALLS:
                out.append(f"{rel}: calls {node.func.id}() (line {node.lineno})")
            elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
                out.append(f"{rel}: uses .{node.attr} (line {node.lineno}); files, variables and waits go through a port")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Log calls
# ---------------------------------------------------------------------------------------------------------------------
def _is_log_call(node: ast.Call) -> bool:
    func = node.func
    if not (isinstance(func, ast.Attribute) and func.attr in LOG_LEVELS):
        return False
    owner = func.value
    name = ""
    if isinstance(owner, ast.Name):
        name = owner.id
    elif isinstance(owner, ast.Attribute):
        name = owner.attr
    return name in LOGGER_NAMES


def logging_violations(tree: DomainTree) -> List[str]:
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
            if not (isinstance(node, ast.Call) and _is_log_call(node)):
                continue
            first = node.args[0] if node.args else None
            if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
                out.append(f"{rel}: a log call (line {node.lineno}) must start with a constant text, not a computed one")
            if len(node.args) > 1:
                out.append(f"{rel}: a log call (line {node.lineno}) takes one text and keywords, not more arguments")
            for keyword in node.keywords:
                if keyword.arg is None:
                    out.append(f"{rel}: a log call (line {node.lineno}) passes **values: name every keyword")
                elif keyword.arg in FORBIDDEN_LOG_KEYS:
                    out.append(f"{rel}: a log call (line {node.lineno}) passes {keyword.arg}=, which can hold a token, a tool value or the user's words")
                elif keyword.arg not in ALLOWED_LOG_KEYS:
                    out.append(f"{rel}: a log call (line {node.lineno}) passes {keyword.arg}=, which is not in the allow-list of log keys")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# dtos/outbound: re-exports only
# ---------------------------------------------------------------------------------------------------------------------
def reexport_violations(tree: DomainTree) -> List[str]:
    out: List[str] = []
    for rel in tree.py_files():
        if not rel.startswith(REEXPORT_FOLDER + "/") or rel.endswith("__init__.py"):
            continue
        parsed = _parse(
            tree.text(rel),
            out,
            rel,
        )
        if parsed is None:
            continue
        has_all = False
        for node in parsed.body:                       # type: ignore[attr-defined]
            if isinstance(
                node,
                ast.ImportFrom,
            ) and node.level == 0 and is_domain_module(node.module or ""):
                continue
            if isinstance(
                node,
                ast.Expr,
            ) and isinstance(
                node.value,
                ast.Constant,
            ) and isinstance(
                node.value.value,
                str,
            ):
                continue
            if isinstance(
                node,
                ast.Assign,
            ) and len(node.targets) == 1 and getattr(
                node.targets[0],
                "id",
                "",
            ) == "__all__":
                has_all = True
                continue
            out.append(f"{rel}: holds more than `from domain... import` and `__all__` (line {node.lineno})")
        if not has_all:
            out.append(f"{rel}: has no __all__")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The outer layers (composition_root -> infrastructure -> application -> domain)
# ---------------------------------------------------------------------------------------------------------------------
INFRASTRUCTURE_MAY_IMPORT_FROM_APPLICATION = ("ports", "dtos")


def outer_violations(application: DomainTree, infrastructure: DomainTree, domain: DomainTree) -> List[str]:
    """`infrastructure` imports only `application.ports` and `application.dtos` and never `domain`; `application` never imports `infrastructure` or
    `composition_root`; `domain` never imports `application`. (The trees are relative to their own folders.)"""
    out: List[str] = []
    for rel in infrastructure.py_files():
        package = ".".join(["infrastructure"] + rel.split("/")[:-1])
        for module in imported_modules(
            infrastructure.text(rel),
            package,
        ):
            parts = module.split(".")
            if is_domain_module(module):
                out.append(f"infrastructure/{rel}: imports {module}; an adapter gets the domain classes from application.dtos")
            elif parts[0] in ("composition_root", "old"):
                out.append(f"infrastructure/{rel}: imports {module}")
            elif parts[0] == "application" and (len(parts) < 2 or parts[1] not in INFRASTRUCTURE_MAY_IMPORT_FROM_APPLICATION):
                out.append(f"infrastructure/{rel}: imports {module}; it may import only application.ports and application.dtos")
    for rel in application.py_files():
        package = _package_name(rel)
        for module in imported_modules(
            application.text(rel),
            package,
        ):
            if module.split(".")[0] in ("infrastructure", "composition_root", "old"):
                out.append(f"application/{rel}: imports {module}")
    for rel in domain.py_files():
        package = ".".join(["domain"] + rel.split("/")[:-1])
        for module in imported_modules(
            domain.text(rel),
            package,
        ):
            if module.split(".")[0] in ("application", "infrastructure", "composition_root", "old"):
                out.append(f"domain/{rel}: imports {module}")
    return out
