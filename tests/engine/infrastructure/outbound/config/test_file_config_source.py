"""T-10.12: the configuration from the folders of the project (the cases of `old/tests/test_config_source.py` and `test_mcp_config.py` about reading the files)."""
import json

import pytest

from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from engine.application.dtos.outbound.config import ConfigError
from engine.infrastructure.outbound.config.environment_settings import EnvironmentSettings
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from tests.support.fakes import FakeSettings, RepositoryConfigSource
from tests.support.assembly import ROOT
from tests.support.flat_resources import RESOURCES_VIEW


def _write(root, relative, file_content, raw=False):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        file_content if raw else json.dumps(file_content),
        encoding="utf-8",
    )


def _source(tmp_path, **settings):
    return FileConfigSource(
        str(tmp_path),
        FakeSettings(settings),
    )


def test_empty_folders_give_empty_results(tmp_path):
    source = _source(tmp_path)
    for load in (
        source.load_profiles,
        source.load_flows,
        source.load_step_defs,
        source.load_model_sets,
        source.load_mcp_servers,
        source.load_state_fields,
    ):
        assert load().items == {} and load().errors == {}


def test_every_kind_of_file_is_read_by_its_name(tmp_path):
    for folder in ("profiles", "flows", "step_defs", "model_sets"):
        _write(tmp_path, f"{folder}/one.json", {"schema_version": 1, "name": "one"})
        _write(tmp_path, f"{folder}/two.json", {"schema_version": 1})
    source = _source(tmp_path)
    for load in (
        source.load_profiles,
        source.load_flows,
        source.load_step_defs,
        source.load_model_sets,
    ):
        assert sorted(load().items) == ["one", "two"] and load().errors == {}


def test_a_file_or_folder_that_starts_with_an_underscore_and_what_is_not_json_are_not_loaded(tmp_path):
    _write(tmp_path, "profiles/real.json", {"schema_version": 1})
    _write(tmp_path, "profiles/_draft.json", {"schema_version": 1})
    _write(tmp_path, "profiles/_unverified/old.json", {"schema_version": 1})
    _write(tmp_path, "profiles/notes.txt", "x", raw=True)
    assert list(_source(tmp_path).load_profiles().items) == ["real"]


def test_invalid_json_names_the_file_and_the_line_and_the_other_files_are_still_loaded(tmp_path):
    _write(tmp_path, "flows/good.json", {"schema_version": 1})
    _write(tmp_path, "flows/broken.json", '{"schema_version": 1,\n "steps": [}', raw=True)
    loaded = _source(tmp_path).load_flows()
    assert list(loaded.items) == ["good"] and loaded.errors["broken"].startswith("flows/broken.json is not valid JSON: line 2, column")


def test_a_file_that_is_not_an_object_is_refused(tmp_path):
    _write(tmp_path, "flows/list.json", [1, 2])
    assert _source(tmp_path).load_flows().errors == {"list": "flows/list.json must hold a JSON object"}


def test_the_name_inside_a_file_must_be_the_name_of_the_file(tmp_path):
    _write(tmp_path, "profiles/chat.json", {"schema_version": 1, "name": "other"})
    assert "its name is 'other', the name of the file is 'chat'" in _source(tmp_path).load_profiles().errors["chat"]


# ---- the MCP servers ------------------------------------------------------------------------------------------------------------------

def test_every_server_of_every_file_is_returned_with_its_variables_expanded_whatever_its_type(tmp_path):
    _write(
        tmp_path,
        "mcps/a.json",
        {
            "dynamics": {
                "type": "streamable_http",
                "url": "${DYN_URL}/mcp",
                "allowed_tools": ["t"],
            },
            "local": {"command": "node", "args": ["${DIR}/x.js"]},
        },
    )
    _write(tmp_path, "mcps/_hidden.json", {"hidden": {"type": "sse", "url": "http://h"}})
    loaded = _source(tmp_path, DYN_URL="http://dyn:8080", DIR="/srv").load_mcp_servers()
    assert set(loaded.items) == {"dynamics", "local", "hidden"} and loaded.errors == {}
    assert loaded.items["dynamics"]["url"] == "http://dyn:8080/mcp" and loaded.items["local"]["args"] == ["/srv/x.js"]


def test_a_variable_that_is_not_set_stays_as_written_so_the_server_can_be_told_apart_from_a_working_one(tmp_path):
    _write(tmp_path, "mcps/a.json", {"dynamics": {"type": "streamable_http", "url": "${DYN_URL}"}})
    assert _source(tmp_path).load_mcp_servers().items["dynamics"]["url"] == "${DYN_URL}"
    assert _source(tmp_path, DYN_URL="").load_mcp_servers().items["dynamics"]["url"] == "${DYN_URL}"


def test_every_string_of_a_file_is_expanded_not_only_the_url(tmp_path):
    _write(
        tmp_path,
        "mcps/a.json",
        {"s": {
            "type": "sse",
            "url": "http://x",
            "nested": {"list": ["${A}", {"deep": "${B}-${A}"}]},
        }},
    )
    nested = _source(tmp_path, A="1", B="2").load_mcp_servers().items["s"]["nested"]
    assert nested == {"list": ["1", {"deep": "2-1"}]}


def test_the_settings_of_a_server_that_are_not_an_object_and_a_file_that_is_not_json_are_errors(tmp_path):
    _write(
        tmp_path,
        "mcps/a.json",
        {"fine": {"type": "sse", "url": "http://x"}, "odd": "just text"},
    )
    _write(tmp_path, "mcps/b.json", "{ nope", raw=True)
    loaded = _source(tmp_path).load_mcp_servers()
    assert list(loaded.items) == ["fine"] and "odd" in loaded.errors and "b" in loaded.errors


def test_the_name_of_a_server_file_is_free_and_is_not_checked(tmp_path):
    _write(
        tmp_path,
        "mcps/anything.json",
        {"name": "not the file name", "srv": {"type": "sse", "url": "http://x"}},
    )
    loaded = _source(tmp_path).load_mcp_servers()
    assert "srv" in loaded.items and "not a server" not in str(loaded.errors)


# ---- the catalog of fields and the prompts ------------------------------------------------------------------------------------------------

def test_the_catalog_of_the_fields_of_the_state_is_read_by_field(tmp_path):
    _write(
        tmp_path,
        "config/state_fields.json",
        {"fields": {"message": {"always": True}, "reply": {}}},
    )
    assert _source(tmp_path).load_state_fields().items == {"message": {"always": True}, "reply": {}}


def test_a_catalog_that_has_no_fields_or_is_not_json_is_an_error_under_its_own_name(tmp_path):
    _write(tmp_path, "config/state_fields.json", {"fields": [1]})
    assert "must hold an object `fields`" in _source(tmp_path).load_state_fields().errors["state_fields"]
    _write(tmp_path, "config/state_fields.json", "nope", raw=True)
    assert "not valid JSON" in _source(tmp_path).load_state_fields().errors["state_fields"]


def test_a_prompt_is_read_by_its_name(tmp_path):
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "p.txt").write_text("the prompt", encoding="utf-8")
    assert _source(tmp_path).load_prompt("prompts/p.txt") == "the prompt"


def test_a_missing_prompt_names_it_and_never_shows_the_path_of_the_machine(tmp_path):
    with pytest.raises(ConfigError) as raised:
        _source(tmp_path).load_prompt("prompts/missing.txt")
    assert "prompts/missing.txt: the prompt cannot be read" in str(raised.value) and str(tmp_path) not in str(raised.value)


@pytest.mark.parametrize(
    "name",
    ["../secret.txt", "prompts/../../secret.txt", "/etc/passwd", "C:\\Windows\\win.ini"],
)
def test_a_prompt_name_cannot_leave_the_project(tmp_path, name):
    with pytest.raises(ConfigError, match="inside the project"):
        _source(tmp_path).load_prompt(name)


# ---- the real repository --------------------------------------------------------------------------------------------------------------------

def test_the_folders_of_the_repository_are_readable_and_hold_no_error():
    source = FileConfigSource(
        str(RESOURCES_VIEW),
        EnvironmentSettings(),
    )
    for load in (
        source.load_profiles,
        source.load_flows,
        source.load_step_defs,
        source.load_model_sets,
        source.load_mcp_servers,
        source.load_state_fields,
    ):
        assert load().errors == {} and load().items
    assert len(source.load_profiles().items) == 9 and len(source.load_step_defs().items) == 16 and "dynamics_microservice" in source.load_mcp_servers().items


def test_it_reads_the_same_files_as_the_in_memory_reader_of_the_tests():
    real, fake = FileConfigSource(
        str(RESOURCES_VIEW),
        FakeSettings(),
    ), RepositoryConfigSource()
    assert real.load_profiles().items == fake.load_profiles().items and real.load_step_defs().items == fake.load_step_defs().items
    assert real.load_state_fields().items == fake.load_state_fields().items


def test_the_real_adapters_assemble_the_whole_agent_with_no_problem_and_a_server_that_is_unset_does_not_disable_its_profiles(monkeypatch):
    monkeypatch.delenv("DYNAMICS_MCP_URL", raising=False)
    source = FileConfigSource(
        str(RESOURCES_VIEW),
        EnvironmentSettings(),
    )
    assembly = AgentAssembler(
        ConfigLoader(source),
        PromptReader(source),
        FileExistenceCheck(FileResources(str(RESOURCES_VIEW))),
        new_known_names(),
    ).assemble()
    assert not assembly.configuration.report.has_problems and len(assembly.configuration.profiles) == 9 and "dynamics_microservice" in assembly.server_names
