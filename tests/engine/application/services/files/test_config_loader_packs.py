"""T-15.3: `ConfigLoader.load_packs` reads every pack through its own source and keeps one block of definitions per pack."""
import json

from engine.application.services.files.config_loader import ConfigLoader
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.support.fakes import FakeConfigSource, FakeSettings


def _write(root, relative, file_content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(file_content),
        encoding="utf-8",
    )


def _pack_source(root):
    return PackConfigSource(
        str(root),
        FakeSettings(),
    )


def _loader():
    return ConfigLoader(FakeConfigSource())


def test_every_good_pack_is_a_block_of_its_own_definitions(tmp_path):
    _write(tmp_path, "default/profiles/chat.json", {"schema_version": 1, "name": "chat"})
    _write(
        tmp_path,
        "default/flows/conversation.json",
        {"schema_version": 1, "name": "conversation"},
    )
    _write(tmp_path, "dynamics/profiles/dynamics.json", {"schema_version": 1, "name": "dynamics"})
    _write(tmp_path, "dynamics/flows/special.json", {"schema_version": 1, "name": "special"})
    snapshot = _loader().load_packs(_pack_source(tmp_path))
    assert sorted(snapshot.packs) == ["default", "dynamics"]
    assert list(snapshot.packs["default"].profiles) == ["chat"]
    assert list(snapshot.packs["default"].flows) == ["conversation"]
    assert list(snapshot.packs["dynamics"].flows) == ["special"]
    assert snapshot.profiles == {}
    assert snapshot.errors == {}


def test_the_same_local_name_in_two_packs_is_two_different_definitions(tmp_path):
    _write(tmp_path, "default/profiles/chat.json", {"schema_version": 1, "name": "chat"})
    _write(
        tmp_path,
        "default/flows/special.json",
        {"schema_version": 1, "name": "special", "about": "default's"},
    )
    _write(tmp_path, "dynamics/profiles/dynamics.json", {"schema_version": 1, "name": "dynamics"})
    _write(
        tmp_path,
        "dynamics/flows/special.json",
        {"schema_version": 1, "name": "special", "about": "dynamics'"},
    )
    snapshot = _loader().load_packs(_pack_source(tmp_path))
    assert snapshot.packs["default"].flows["special"]["about"] == "default's"
    assert snapshot.packs["dynamics"].flows["special"]["about"] == "dynamics'"


def test_a_problem_of_the_listing_and_one_inside_a_pack_are_both_in_the_errors(tmp_path):
    _write(tmp_path, "dynamics/profiles/dynamics.json", {"schema_version": 99, "name": "dynamics"})
    snapshot = _loader().load_packs(_pack_source(tmp_path))
    assert "packs" in snapshot.errors
    assert "packs/dynamics/profiles/dynamics" in snapshot.errors
    assert snapshot.has_errors() is True


def test_a_pack_that_cannot_be_used_is_not_a_block(tmp_path):
    _write(tmp_path, "default/profiles/chat.json", {"schema_version": 1, "name": "chat"})
    (tmp_path / "robot").mkdir()
    snapshot = _loader().load_packs(_pack_source(tmp_path))
    assert list(snapshot.packs) == ["default"]
    assert "packs/robot" in snapshot.errors
