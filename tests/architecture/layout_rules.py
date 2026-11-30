"""The rules of the three-module layout of T-12 ([PR-006](docs/proposals/PR-006_engine-and-session-runtime-tree.md)), shared by the guard tests of T-12.2.

Two things are written here as data and as functions over files read as text (nothing is imported or run):

1. The PLAN: where every file of `domain/`, `application/` and `infrastructure/` goes (`FILE_RULES`, `PREFIX_RULES`; a file rule beats a folder rule, and the
   longest folder wins). It is the executable form of `docs/tasks/T-12_three-module-layout/old-to-new.md` and of the answers of Q14.
2. The MODULE RULE: `engine` imports nothing of the others; `session_runtime` reads `engine/domain` (the shared kernel, Q14-1 A) and, only from its own outbound
   side, the engine's inbound doors; `client_connection` reads only the inbound doors of the runtime; inside a module `domain <- application <- infrastructure`.
   An import that breaks the module rule is HARD; an import that reaches a door's module without going through the door is to REWIRE.

`import_findings` works the same on the current files (through the plan) and on the real tree (when the folders exist): it takes the files as
{path: text} and returns the findings as tuples (kind, reason, source, destination).
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENGINE = "engine"
RUNTIME = "session_runtime"
CLIENT = "client_connection"
MODULES = (
    ENGINE,
    RUNTIME,
    CLIENT,
)
LEGACY_FOLDERS = (
    "domain",
    "application",
    "infrastructure",
)

HARD = "hard"
REWIRE = "rewire"

SESSION_OBJECTS = "session_runtime/domain/base_objects/session_objects"
RUNTIME_MODEL = "session_runtime/application/runtime/model"

# The doors a module may use of the module below it (PR-006 section 1).
ENGINE_DOORS_FOR_THE_RUNTIME = (
    "engine/application/dtos/inbound/",
    "engine/infrastructure/inbound/",
)
RUNTIME_SIDES_THAT_MAY_CALL_THE_ENGINE = (
    "session_runtime/infrastructure/outbound/",
    "session_runtime/application/ports/outbound/",
    "session_runtime/application/dtos/outbound/",
    "session_runtime/application/mappers/outbound/",
)
RUNTIME_DOORS_FOR_THE_CLIENT = (
    "session_runtime/application/dtos/inbound/",
    "session_runtime/infrastructure/inbound/",
)

# What the plan expects today (2026-11-24). A change here is a change of the plan: run `scripts/check_layout.py` (T-12.3) and update the tasks.
EXPECTED_FILES_WITHOUT_INIT = 339
EXPECTED_REWIRE_IMPORTS = 0
KNOWN_HARD_IMPORTS: frozenset = frozenset()   # emptied by T-12.12: the engine imports nothing of the runtime

FILE_RULES: Dict[str, str] = {
    # Q14-6 C: the runtime decides retries and fallbacks; the engine makes ONE call to ONE model
    "application/gateways/model/fallback_caller.py": RUNTIME_MODEL + "/fallback_caller.py",
    "application/gateways/model/model_answer.py": RUNTIME_MODEL + "/model_answer.py",
    "application/gateways/model/model_caller.py": RUNTIME_MODEL + "/model_caller.py",
    "application/gateways/model/retry_wait.py": RUNTIME_MODEL + "/retry_wait.py",
    "application/gateways/model/retrying_caller.py": RUNTIME_MODEL + "/retrying_caller.py",
    "domain/operations/failure/agent_failure.py": "session_runtime/domain/operations/failure/agent_failure.py",
    "domain/operations/failure/apology.py": "session_runtime/domain/operations/failure/apology.py",
    "domain/operations/failure/retry_rules.py": "session_runtime/domain/operations/failure/retry_rules.py",
    # the inbound dtos of the runtime, one folder per operation
    "application/dtos/inbound/base_request_dto.py": "session_runtime/application/dtos/inbound/base/base_request_dto.py",
    "application/dtos/inbound/base_response_dto.py": "session_runtime/application/dtos/inbound/base/base_response_dto.py",
    "application/dtos/inbound/end_session_request_dto.py": "session_runtime/application/dtos/inbound/end_session/end_session_request_dto.py",
    "application/dtos/inbound/end_session_response_dto.py": "session_runtime/application/dtos/inbound/end_session/end_session_response_dto.py",
    "application/dtos/inbound/message_received_request_dto.py": "session_runtime/application/dtos/inbound/message/message_received_request_dto.py",
    "application/dtos/inbound/message_received_response_dto.py": "session_runtime/application/dtos/inbound/message/message_received_response_dto.py",
    "application/dtos/inbound/start_session_request_dto.py": "session_runtime/application/dtos/inbound/start_session/start_session_request_dto.py",
    "application/dtos/inbound/start_session_response_dto.py": "session_runtime/application/dtos/inbound/start_session/start_session_response_dto.py",
    "application/mappers/inbound/helpers/message_response_mapper.py": "session_runtime/application/mappers/inbound/message/message_response_mapper.py",
    # the package of the message mapper follows its only module
    "application/mappers/inbound/helpers/__init__.py": "session_runtime/application/mappers/inbound/message/__init__.py",
    # the frozen classes that were filed as entities are value objects
    "domain/base_objects/agent_configuration/entities/assembly_report.py": "engine/domain/base_objects/agent_configuration/value_objects/assembly_report.py",
    "domain/base_objects/llm/_shared/entities/tokens_usage.py": "engine/domain/base_objects/llm/_shared/value_objects/tokens_usage.py",
    "domain/base_objects/model_set/entities/price_list.py": "engine/domain/base_objects/model_set/value_objects/price_list.py",
    "domain/base_objects/movement/entities/gesture.py": SESSION_OBJECTS + "/movement/value_objects/gesture.py",
    "domain/base_objects/session/entities/pause.py": SESSION_OBJECTS + "/session/value_objects/pause.py",
    # objects that change side
    "domain/base_objects/mcp/value_objects/direct_call.py": SESSION_OBJECTS + "/tool_call/value_objects/direct_call.py",
    "application/gateways/tools/direct_tool_call.py": "session_runtime/application/runtime/tools/direct_tool_call.py",
    "application/gateways/tools/context_tool_activity.py": "session_runtime/application/runtime/tools/context_tool_activity.py",
    "application/gateways/tools/scoped_tools.py": "session_runtime/application/runtime/tools/scoped_tools.py",
    "application/gateways/tools/tool_servers.py": "session_runtime/application/runtime/tools/tool_servers.py",
    "application/gateways/tools/tool_wait_limit.py": "session_runtime/application/runtime/tools/tool_wait_limit.py",
    "application/gateways/tools/wait_budget_holder.py": "session_runtime/application/runtime/tools/wait_budget_holder.py",
    "application/gateways/files/schema_loader.py": "session_runtime/application/runtime/llm/schemas/schema_loader.py",
    "application/engine/assembly/assembly_result.py": "engine/domain/base_objects/agent_configuration/value_objects/assembly_result.py",
    "application/engine/flow/built_flow.py": SESSION_OBJECTS + "/flow_run/value_objects/built_flow.py",
    "application/engine/steps/step_builder.py": "session_runtime/application/selector/step_builder.py",
    "application/engine/flow/flow_builder.py": "session_runtime/application/selector/flow_builder.py",
    "application/engine/profile/profile_gate.py": "session_runtime/application/selector/profile_gate.py",
    "application/engine/profile/state_inputs.py": "session_runtime/application/selector/state_inputs.py",
    "application/gateways/tools/tool_scopes.py": "session_runtime/application/selector/tool_scopes.py",
    "application/ports/inbound/session_port.py": "session_runtime/application/ports/inbound/session_port.py",
    "application/ports/inbound/tool_activity_port.py": "engine/application/ports/inbound/tool_activity_port.py",
    "domain/base_objects/profile/helpers/decide_access.py": SESSION_OBJECTS + "/profile_access/helpers/decide_access.py",
    "domain/base_objects/profile/value_objects/access_decision.py": SESSION_OBJECTS + "/profile_access/value_objects/access_decision.py",
    "domain/base_objects/profile/value_objects/access_reason.py": SESSION_OBJECTS + "/profile_access/value_objects/access_reason.py",
    "domain/base_objects/movement/value_objects/speech_rate.py": "engine/domain/base_objects/settings/value_objects/speech_rate.py",
    "domain/base_objects/session/value_objects/history_limit.py": "engine/domain/base_objects/settings/value_objects/history_limit.py",
    # the declarations of a flow stay in the engine, its run state goes to the runtime
    "domain/base_objects/flow/flow.py": "engine/domain/base_objects/flow/flow.py",
    "domain/base_objects/flow/value_objects/flow_name.py": "engine/domain/base_objects/flow/value_objects/flow_name.py",
    "domain/base_objects/flow/value_objects/hook_name.py": "engine/domain/base_objects/flow/value_objects/hook_name.py",
    "domain/base_objects/flow/value_objects/pause_condition_name.py": "engine/domain/base_objects/flow/value_objects/pause_condition_name.py",
    "domain/base_objects/flow/value_objects/pause_kind.py": "engine/domain/base_objects/flow/value_objects/pause_kind.py",
    "domain/base_objects/flow/value_objects/step_ref.py": "engine/domain/base_objects/flow/value_objects/step_ref.py",
    # the client surface
    "infrastructure/inbound/http/message_answer.py": "client_connection/application/mappers/outbound/message_answer.py",
    "infrastructure/inbound/http/correlation_id.py": "client_connection/application/mappers/inbound/http_request_mapper.py",
}

PREFIX_RULES: Dict[str, str] = {
    "domain/base_objects/_shared": "engine/domain/base_objects/_shared",
    "domain/base_objects/agent_configuration": "engine/domain/base_objects/agent_configuration",
    "domain/base_objects/model_set": "engine/domain/base_objects/model_set",
    "domain/base_objects/prompt": "engine/domain/base_objects/prompt",
    "domain/base_objects/mcp": "engine/domain/base_objects/mcp",
    "domain/base_objects/llm/response": "session_runtime/domain/base_objects/default_response",
    "domain/base_objects/llm": "engine/domain/base_objects/llm",
    "domain/base_objects/step": "engine/domain/base_objects/step",
    "domain/base_objects/profile": "engine/domain/base_objects/profile",
    "domain/base_objects/flow": SESSION_OBJECTS + "/flow_run",
    "domain/base_objects/session": SESSION_OBJECTS + "/session",
    "domain/base_objects/user": SESSION_OBJECTS + "/user",
    "domain/base_objects/movement": SESSION_OBJECTS + "/movement",
    "domain/operations/assembly": "engine/domain/operations/assembly",
    "domain/operations/metrics": "engine/domain/operations/metrics",
    "domain/operations/failure": "engine/domain/operations/failure",
    "domain/operations": "session_runtime/domain/operations",
    "application/ports/outbound": "engine/application/ports/outbound",
    "application/dtos/inbound": "session_runtime/application/dtos/inbound",
    "application/dtos/outbound": "engine/application/dtos/outbound",
    "application/mappers": "session_runtime/application/mappers",
    "application/gateways": "engine/application/services",
    "application/engine/assembly": "engine/application/assembly",
    "application/engine": "session_runtime/application/runtime",
    "infrastructure/inbound": "client_connection/infrastructure/inbound",
    "infrastructure/outbound": "engine/infrastructure/outbound",
}


# ---------------------------------------------------------------------------------------------------------------------
# The plan: where a file goes
# ---------------------------------------------------------------------------------------------------------------------
def new_place_of(old_path: str) -> Optional[str]:
    """The new path of a file of the current layout, or None when no rule covers it. A file rule beats a folder rule; the longest folder wins."""
    if old_path in FILE_RULES:
        return FILE_RULES[old_path]
    best_prefix = ""
    for prefix in PREFIX_RULES:
        covers = old_path == prefix or old_path.startswith(prefix + "/")
        if covers and len(prefix) > len(best_prefix):
            best_prefix = prefix
    if not best_prefix:
        return None
    return PREFIX_RULES[best_prefix] + old_path[len(best_prefix):]


def plan_of(old_paths: List[str]) -> Tuple[Dict[str, str], List[str], Dict[str, List[str]]]:
    """(old path -> new path, the old paths no rule covers, the new paths that two old files share)."""
    places: Dict[str, str] = {}
    uncovered: List[str] = []
    for old_path in sorted(old_paths):
        new_path = new_place_of(old_path)
        if new_path is None:
            uncovered.append(old_path)
        else:
            places[old_path] = new_path
    owners: Dict[str, List[str]] = {}
    for old_path, new_path in places.items():
        owners.setdefault(new_path, []).append(old_path)
    shared: Dict[str, List[str]] = {}
    for new_path, old_paths_here in owners.items():
        if len(old_paths_here) > 1:
            shared[new_path] = old_paths_here
    return places, uncovered, shared


def without_init_files(paths) -> List[str]:
    return [path for path in paths if not path.endswith("__init__.py")]


# ---------------------------------------------------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------------------------------------------------
def load_python_files(folders, root: Path = PROJECT_ROOT) -> Dict[str, str]:
    """{path relative to the project, with '/': text} of every `.py` under the folders that exist."""
    files: Dict[str, str] = {}
    for folder in folders:
        folder_path = root / folder
        if not folder_path.is_dir():
            continue
        for path in sorted(folder_path.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            relative = path.relative_to(root).as_posix()
            files[relative] = path.read_text(encoding="utf-8")
    return files


def module_name_of(path: str) -> str:
    return path[: -len(".py")].replace("/", ".")


def imported_names(source: str) -> Set[str]:
    """Every dotted name a file imports: `a.b` for `import a.b` and both `a.b` and `a.b.c` for `from a.b import c`."""
    names: Set[str] = set()
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            for alias in node.names:
                names.add(node.module + "." + alias.name)
    return names


# ---------------------------------------------------------------------------------------------------------------------
# The module rule
# ---------------------------------------------------------------------------------------------------------------------
def module_of(path: str) -> str:
    return path.split("/")[0]


def layer_of(path: str) -> str:
    parts = path.split("/")
    if len(parts) < 3:
        return ""
    return parts[1]


def judge_import(source: str, destination: str) -> Optional[Tuple[str, str]]:
    """None when `source` may import `destination` (both new paths), else (HARD or REWIRE, the reason)."""
    source_module = module_of(source)
    destination_module = module_of(destination)
    source_layer = layer_of(source)
    destination_layer = layer_of(destination)

    if source_module == ENGINE and destination_module != ENGINE:
        return HARD, "engine imports " + destination_module
    if source_module == RUNTIME and destination_module == CLIENT:
        return HARD, "session_runtime imports client_connection"
    if source_module == CLIENT and destination_module == ENGINE:
        return HARD, "client_connection imports engine"

    if source_module == CLIENT and destination_module == RUNTIME:
        through_a_door = destination.startswith(RUNTIME_DOORS_FOR_THE_CLIENT)
        if through_a_door and source_layer != "domain":
            return None
        return REWIRE, "client_connection reaches the runtime beyond its inbound doors"

    if source_module == RUNTIME and destination_module == ENGINE:
        if destination_layer == "domain":
            return None
        through_a_door = destination.startswith(ENGINE_DOORS_FOR_THE_RUNTIME)
        from_the_outbound_side = source.startswith(RUNTIME_SIDES_THAT_MAY_CALL_THE_ENGINE)
        if through_a_door and from_the_outbound_side:
            return None
        return REWIRE, "session_runtime reaches the engine beyond its inbound doors"

    if source_module == destination_module:
        if source_layer == "domain" and destination_layer != "domain":
            return HARD, "domain imports " + destination_layer
        if source_layer == "application" and destination_layer == "infrastructure":
            return HARD, "application imports infrastructure"
    return None


def import_findings(texts_by_path: Dict[str, str], module_paths: Dict[str, str]) -> Set[Tuple[str, str, str, str]]:
    """The imports that break the module rule.

    `texts_by_path` is {new path: text}; `module_paths` is {dotted name of a module as the text writes it: new path of its file}. On the current files the
    names are the old ones and the paths the new ones (the plan); on the real tree both are the same.
    """
    findings: Set[Tuple[str, str, str, str]] = set()
    for source, text in texts_by_path.items():
        if source.endswith("__init__.py"):
            continue
        for name in imported_names(text):
            destination = module_paths.get(name)
            if destination is None or destination == source:
                continue
            verdict = judge_import(source, destination)
            if verdict is not None:
                kind, reason = verdict
                findings.add((kind, reason, source, destination))
    return findings


TABLE_RELATIVE_PATH = "docs/tasks/T-12_three-module-layout/old-to-new.md"
TABLE_ROW = re.compile(r"^\| `([^`]+)` \| `([^`]+)` \|")


def table_pairs(root: Path = PROJECT_ROOT) -> List[Tuple[str, str]]:
    """The (old path, new path) rows of `old-to-new.md`: the record of the plan that stays true while the files move."""
    table_path = root / TABLE_RELATIVE_PATH
    pairs: List[Tuple[str, str]] = []
    if not table_path.is_file():
        return pairs
    for line in table_path.read_text(encoding="utf-8").splitlines():
        match = TABLE_ROW.match(line)
        if match is not None:
            pairs.append((match.group(1), match.group(2)))
    return pairs


def already_moved_pairs(old_files: Dict[str, str], root: Path = PROJECT_ROOT) -> List[Tuple[str, str]]:
    """The rows of the table whose file has already moved: the old path is gone and the new one is there."""
    moved: List[Tuple[str, str]] = []
    for old_path, new_path in table_pairs(root):
        if old_path not in old_files and (root / new_path).is_file():
            moved.append((old_path, new_path))
    return moved


def plan_findings(root: Path = PROJECT_ROOT) -> Tuple[Dict[str, str], List[str], Dict[str, List[str]], Set[Tuple[str, str, str, str]]]:
    """The plan over the files as they are today, while they move: (places, uncovered, shared, findings).

    `places` has a row for every file of the plan: the files still in the old folders (placed by the rules) and the ones that already moved (their old path
    comes from `old-to-new.md`). `findings` look at the imports of both and of every other file of the new tree.
    """
    old_files = load_python_files(LEGACY_FOLDERS, root)
    places, uncovered, shared = plan_of(list(old_files))
    new_files = load_python_files(MODULES, root)
    texts_by_new_path: Dict[str, str] = dict(new_files)
    module_paths: Dict[str, str] = {}
    for new_path in new_files:
        module_paths[module_name_of(new_path)] = new_path
    for old_path, new_path in places.items():
        texts_by_new_path[new_path] = old_files[old_path]
        module_paths[module_name_of(old_path)] = new_path
    for old_path, new_path in already_moved_pairs(old_files, root):
        places[old_path] = new_path
        module_paths[module_name_of(old_path)] = new_path
    findings = import_findings(texts_by_new_path, module_paths)
    return places, uncovered, shared, findings


def real_tree_findings(root: Path = PROJECT_ROOT) -> Set[Tuple[str, str, str, str]]:
    """The module rule over the real folders `engine/`, `session_runtime/` and `client_connection/`."""
    files = load_python_files(MODULES, root)
    module_paths = {module_name_of(path): path for path in files}
    return import_findings(files, module_paths)


def findings_of_kind(findings, kind: str) -> List[Tuple[str, str, str, str]]:
    return sorted(finding for finding in findings if finding[0] == kind)


def hard_pairs(findings) -> Set[Tuple[str, str]]:
    pairs: Set[Tuple[str, str]] = set()
    for kind, _, source, destination in findings:
        if kind == HARD:
            pairs.add((source, destination))
    return pairs


def sentences_of(findings) -> List[str]:
    """One sentence per finding, for an assertion message."""
    return [f"{reason}: {source} -> {destination}" for _, reason, source, destination in sorted(findings)]
