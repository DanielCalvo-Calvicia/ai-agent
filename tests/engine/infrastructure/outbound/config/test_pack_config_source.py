"""T-15.3: the packs found in a folder, each read as if it were the whole `resources/`, and the profiles merged under their public names."""
import json

import pytest

from engine.application.dtos.outbound.config import ConfigError
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.support.fakes import FakeSettings


def _write(root, relative, file_content, raw=False):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        file_content if raw else json.dumps(file_content),
        encoding="utf-8",
    )


def _profile(root, pack, name):
    _write(
        root,
        f"{pack}/profiles/{name}.json",
        {"schema_version": 1, "name": name},
    )


def _source(root, **settings):
    return PackConfigSource(
        str(root),
        FakeSettings(settings),
    )


def test_a_folder_with_default_and_another_pack_gives_both_with_their_profiles(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "default", "identification")
    _profile(tmp_path, "dynamics", "dynamics")
    listing = _source(tmp_path).list_packs()
    assert listing.errors == {}
    assert sorted(listing.packs) == ["default", "dynamics"]
    default_profiles = []
    for profile in listing.packs["default"].profiles:
        default_profiles.append(profile.value)
    assert default_profiles == ["chat", "identification"]
    assert listing.packs["default"].is_default is True
    assert listing.packs["dynamics"].is_default is False


def test_the_profiles_of_every_pack_are_merged_under_their_public_names(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _profile(tmp_path, "dynamics", "dynamics_fast")
    merged = _source(tmp_path).load_profiles()
    assert sorted(merged.items) == ["default-chat", "dynamics-dynamics", "dynamics-dynamics_fast"]
    assert merged.errors == {}


def test_a_profile_file_that_cannot_be_read_is_named_under_its_public_name(tmp_path):
    _profile(tmp_path, "default", "chat")
    _write(tmp_path, "default/profiles/broken.json", "{not json", raw=True)
    merged = _source(tmp_path).load_profiles()
    assert list(merged.items) == ["default-chat"]
    assert list(merged.errors) == ["default-broken"]


def test_the_pack_default_must_exist(tmp_path):
    _profile(tmp_path, "dynamics", "dynamics")
    listing = _source(tmp_path).list_packs()
    assert "default" in listing.errors["packs"]
    assert list(listing.packs) == ["dynamics"]


def test_a_missing_packs_folder_is_a_missing_default(tmp_path):
    listing = _source(tmp_path / "nothing_here").list_packs()
    assert listing.packs == {}
    assert "default" in listing.errors["packs"]


@pytest.mark.parametrize(
    "folder_name",
    [
        "My-Pack",
        "my-pack",
        "Pack",
    ],
)
def test_a_folder_that_is_not_a_valid_pack_name_is_named_in_the_errors(tmp_path, folder_name):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, folder_name, "chat")
    listing = _source(tmp_path).list_packs()
    assert f"packs/{folder_name}" in listing.errors
    assert folder_name not in listing.packs
    assert "default" in listing.packs


def test_an_empty_pack_folder_is_refused_naming_the_folder(tmp_path):
    _profile(tmp_path, "default", "chat")
    (tmp_path / "robot").mkdir()
    listing = _source(tmp_path).list_packs()
    assert "empty" in listing.errors["packs/robot"]
    assert "robot" not in listing.packs


def test_a_pack_with_no_profile_is_refused_naming_the_folder(tmp_path):
    _profile(tmp_path, "default", "chat")
    _write(tmp_path, "robot/flows/movement.json", {"schema_version": 1, "name": "movement"})
    listing = _source(tmp_path).list_packs()
    assert "no profile" in listing.errors["packs/robot"]
    assert "robot" not in listing.packs


def test_a_profile_file_with_a_dash_in_its_name_is_refused_with_the_pack_named(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "robot", "fast-move")
    listing = _source(tmp_path).list_packs()
    assert "packs/robot" in listing.errors
    assert "robot" not in listing.packs


def test_folders_that_start_with_an_underscore_or_a_dot_and_plain_files_are_ignored(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "_old", "chat")
    _profile(tmp_path, ".hidden", "chat")
    _write(tmp_path, "README.md", "about the packs", raw=True)
    listing = _source(tmp_path).list_packs()
    assert listing.errors == {}
    assert list(listing.packs) == ["default"]


def test_pack_json_declares_the_variables_the_pack_needs(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _write(tmp_path, "dynamics/pack.json", {"requires_env": ["DYNAMICS_MCP_URL"]})
    listing = _source(tmp_path).list_packs()
    assert listing.packs["dynamics"].requires_env.values == ("DYNAMICS_MCP_URL",)
    assert len(listing.packs["default"].requires_env) == 0


@pytest.mark.parametrize(
    "pack_json",
    [
        "{not json",
        '{"requires_envs": []}',
        '["DYNAMICS_MCP_URL"]',
        '{"requires_env": "DYNAMICS_MCP_URL"}',
        '{"requires_env": ["lower_case"]}',
    ],
)
def test_a_bad_pack_json_refuses_that_pack_only(tmp_path, pack_json):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _write(tmp_path, "dynamics/pack.json", pack_json, raw=True)
    listing = _source(tmp_path).list_packs()
    assert "packs/dynamics" in listing.errors
    assert "pack.json" in listing.errors["packs/dynamics"]
    assert list(listing.packs) == ["default"]


def test_a_pack_is_read_as_if_its_folder_were_the_whole_resources(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _write(tmp_path, "dynamics/prompts/own.txt", "the prompt of dynamics", raw=True)
    _write(tmp_path, "default/prompts/own.txt", "the prompt of default", raw=True)
    dynamics = _source(tmp_path).source_of("dynamics")
    assert list(dynamics.load_profiles().items) == ["dynamics"]
    assert dynamics.load_prompt("prompts/own.txt") == "the prompt of dynamics"
    assert _source(tmp_path).source_of("default").load_prompt("prompts/own.txt") == "the prompt of default"


def test_a_prompt_path_cannot_leave_its_pack(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _write(tmp_path, "default/prompts/own.txt", "the prompt of default", raw=True)
    dynamics = _source(tmp_path).source_of("dynamics")
    with pytest.raises(ConfigError):
        dynamics.load_prompt("../default/prompts/own.txt")


@pytest.mark.parametrize(
    "pack_name",
    [
        "nope",
        "My-Pack",
        "_old",
        "../x",
    ],
)
def test_a_name_that_is_not_a_pack_is_refused(tmp_path, pack_name):
    _profile(tmp_path, "default", "chat")
    (tmp_path / "_old").mkdir()
    with pytest.raises(ConfigError):
        _source(tmp_path).source_of(pack_name)


def test_the_fingerprint_changes_when_a_pack_is_added_or_a_file_of_it_changes(tmp_path):
    _profile(tmp_path, "default", "chat")
    source = _source(tmp_path)
    first = source.fingerprint()
    assert source.fingerprint() == first
    _profile(tmp_path, "dynamics", "dynamics")
    second = source.fingerprint()
    assert second != first
    _write(tmp_path, "dynamics/pack.json", {"requires_env": ["DYNAMICS_MCP_URL"]})
    third = source.fingerprint()
    assert third != second
    _write(
        tmp_path,
        "dynamics/profiles/dynamics.json",
        {"schema_version": 1, "name": "dynamics", "about": "longer"},
    )
    assert source.fingerprint() != third


def test_a_packs_folder_exists_or_it_does_not(tmp_path):
    assert _source(tmp_path / "nothing").exists() is False
    assert _source(tmp_path).exists() is True


def test_the_files_of_a_pack_are_read_from_its_own_folder(tmp_path):
    _profile(tmp_path, "default", "chat")
    _profile(tmp_path, "dynamics", "dynamics")
    _write(tmp_path, "dynamics/schema/own.json", {"who": "dynamics"})
    _write(tmp_path, "default/schema/own.json", {"who": "default"})
    source = _source(tmp_path)
    assert source.resources_of("dynamics").read_json("schema/own.json") == {"who": "dynamics"}
    assert source.resources_of("default").read_json("schema/own.json") == {"who": "default"}
    with pytest.raises(ConfigError):
        source.resources_of("nope")
