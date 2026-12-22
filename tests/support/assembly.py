"""What the tests of `assembly` build: the real files of the repository as plain data (to be broken on purpose), a configuration source over them, and an assembler."""
import copy
import json
import pathlib

from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from tests.support.fakes import FakeConfigSource, RepositoryConfigSource, RepositoryResources
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[2]
KINDS = ("profiles", "flows", "step_defs", "model_sets")


def _folder(name):
    documents = {}
    for path in sorted((RESOURCES_VIEW / name).glob("*.json")):
        if path.name.startswith("_"):
            continue
        documents[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return documents


def real_items():
    """The files of the repository as `{kind: {name: parsed file}}`, a deep copy a test may change."""
    items = {kind: _folder(kind) for kind in KINDS}
    servers = {}
    for file in _folder("mcps").values():
        servers.update(file)
    items["mcp_servers"] = servers
    items["state_fields"] = json.loads((RESOURCES_VIEW / "config" / "state_fields.json").read_text(encoding="utf-8"))["fields"]
    return copy.deepcopy(items)


def real_prompts():
    return {path.relative_to(RESOURCES_VIEW).as_posix(): path.read_text(encoding="utf-8") for path in (RESOURCES_VIEW / "prompts").rglob("*.txt")}


def assembler(source=None, resources=None):
    source = source or RepositoryConfigSource()
    return AgentAssembler(
        ConfigLoader(source),
        PromptReader(source),
        FileExistenceCheck(resources or RepositoryResources()),
        new_known_names(),
    )


def broken(change, errors=None):
    """An assembler over the real files after `change(items, prompts)` has changed them."""
    items, prompts = real_items(), real_prompts()
    change(items, prompts)
    return assembler(FakeConfigSource(items, errors, prompts))


def problems_of(assembly_result, key):
    from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
    return assembly_result.configuration.report.problems_of(ProblemKey.of(key))
