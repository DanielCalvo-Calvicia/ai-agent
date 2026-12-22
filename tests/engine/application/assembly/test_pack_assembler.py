"""T-15.4: every pack is assembled on its own with the checks of the whole agent; any problem anywhere makes the result unusable, naming where it is."""
import json
import pathlib
import shutil

from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.pack_assembler import PackAssembler
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.support.fakes import FakeSettings
from tests.support.flat_resources import RESOURCES_VIEW

REAL_RESOURCES = RESOURCES_VIEW


def _pack(packs_folder, name):
    """A pack that is a copy of the real `resources/`: it assembles as the whole agent does today."""
    shutil.copytree(
        REAL_RESOURCES,
        packs_folder / name,
    )
    return packs_folder / name


def _assembler(packs_folder, **settings):
    return PackAssembler(
        PackConfigSource(
            str(packs_folder),
            FakeSettings(settings),
        ),
        new_known_names(),
        FakeSettings(settings),
    )


def test_two_good_packs_are_two_assemblies_and_their_profiles_have_public_names(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    assert packed.problems == {} and packed.is_usable()
    assert packed.pack_names == ["default", "extra"]
    public = packed.public_profiles()
    assert "default-chat" in public and "extra-chat" in public and "extra-special" in public
    assert len(public) == 18


def test_a_name_is_local_to_its_pack(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    default_steps = packed.assemblies["default"].configuration.steps
    extra_steps = packed.assemblies["extra"].configuration.steps
    assert "triage_specialist" in default_steps and "triage_specialist" in extra_steps
    assert default_steps["triage_specialist"] is not extra_steps["triage_specialist"]


def test_a_public_name_is_located_in_its_pack(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    assert packed.locate("extra-chat") == ("extra", "chat")
    assert packed.locate("default-dynamics_fast") == ("default", "dynamics_fast")
    for name in ("chat", "nope-chat", "extra-nope", "extra", "", "Extra-Chat"):
        assert packed.locate(name) is None, name


def test_the_pack_default_is_required(tmp_path):
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    assert "packs" in packed.problems and "default" in packed.problems["packs"]
    assert packed.is_usable() is False and packed.default_usable() is False


def test_a_broken_file_of_any_pack_makes_everything_unusable_and_is_named(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "profiles" / "chat.json").write_text("{ broken", encoding="utf-8")
    packed = _assembler(tmp_path).assemble()
    assert packed.is_usable() is False
    assert "packs/extra/profiles/chat" in packed.problems
    assert not any(key.startswith("packs/default") for key in packed.problems)
    assert "extra-chat" not in packed.public_profiles() and "default-chat" in packed.public_profiles()


def test_a_missing_file_a_flow_needs_is_named_in_its_pack(tmp_path):
    default = _pack(tmp_path, "default")
    (default / "flows" / "conversation.json").unlink()
    packed = _assembler(tmp_path).assemble()
    assert packed.is_usable() is False
    assert any(key.startswith("packs/default/") for key in packed.problems)


def test_a_variable_a_pack_needs_and_is_not_set_stops_it_naming_the_variable_not_a_value(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "pack.json").write_text(
        json.dumps({"requires_env": ["EXTRA_NEEDS_THIS"]}),
        encoding="utf-8",
    )
    packed = _assembler(tmp_path).assemble()
    assert packed.is_usable() is False
    assert "packs/extra/env/EXTRA_NEEDS_THIS" in packed.problems


def test_the_same_pack_is_good_when_the_variable_is_set(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "pack.json").write_text(
        json.dumps({"requires_env": ["EXTRA_NEEDS_THIS"]}),
        encoding="utf-8",
    )
    packed = _assembler(tmp_path, EXTRA_NEEDS_THIS="a value that is never printed").assemble()
    assert packed.is_usable() is True


def test_an_empty_variable_counts_as_not_set(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "pack.json").write_text(
        json.dumps({"requires_env": ["EXTRA_NEEDS_THIS"]}),
        encoding="utf-8",
    )
    packed = _assembler(tmp_path, EXTRA_NEEDS_THIS="  ").assemble()
    assert packed.is_usable() is False


def test_an_empty_pack_folder_is_a_problem_of_that_folder(tmp_path):
    _pack(tmp_path, "default")
    (tmp_path / "robot").mkdir()
    packed = _assembler(tmp_path).assemble()
    assert "packs/robot" in packed.problems
    assert packed.is_usable() is False


def test_a_default_pack_whose_profiles_are_all_broken_cannot_run(tmp_path):
    default = _pack(tmp_path, "default")
    for profile_file in (default / "profiles").glob("*.json"):
        profile_file.write_text("{ broken", encoding="utf-8")
    packed = _assembler(tmp_path).assemble()
    assert packed.default_usable() is False and packed.is_usable() is False


def test_there_is_a_packs_folder_or_there_is_not(tmp_path):
    assert _assembler(tmp_path / "nothing").in_use() is False
    assert _assembler(tmp_path).in_use() is True


# ---- T-15.14: what the runtime reads of the packs --------------------------------------------------------------------------------------------

def test_the_servers_of_every_pack_are_one_list_and_a_server_named_the_same_is_one_server(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    names = [server.name.value for server in packed.servers()]
    assert packed.problems == {} and len(names) == len(set(names)) and "dynamics_microservice" in names


def test_two_packs_that_set_the_same_server_differently_are_refused_naming_the_second(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    server_file = extra / "mcps" / "dynamics_microservice.json"
    server = json.loads(server_file.read_text(encoding="utf-8"))
    server["dynamics_microservice"]["allowed_tools"] = ["customer_card"]
    server_file.write_text(
        json.dumps(server),
        encoding="utf-8",
    )
    packed = _assembler(tmp_path).assemble()
    assert packed.is_usable() is False
    assert "packs/extra/mcps/dynamics_microservice" in packed.problems


def test_the_hash_of_a_profile_is_asked_by_its_public_name(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    assert packed.hash_of("extra-chat") == packed.assemblies["extra"].hashes.hash_of("chat")
    assert packed.hash_of("chat") is None and packed.hash_of("extra-nope") is None


def test_the_merged_assembly_is_the_default_pack_with_the_servers_of_every_pack(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    packed = _assembler(tmp_path).assemble()
    merged = packed.merged_assembly()
    assert merged.configuration is packed.assemblies["default"].configuration
    assert merged.server_names == [server.name.value for server in packed.servers()]


def test_the_change_between_two_packs_is_by_public_name(tmp_path):
    from engine.domain.operations.assembly.configuration_changes import packed_change_between

    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    before = _assembler(tmp_path).assemble()
    profile_file = extra / "profiles" / "chat.json"
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    profile["models"] = "claude_mixed"
    profile_file.write_text(
        json.dumps(profile),
        encoding="utf-8",
    )
    after = _assembler(tmp_path).assemble()
    change = packed_change_between(before, after)
    assert change.profiles_changed == ("extra-chat",) and change.profiles_added == () and change.profiles_removed == ()
    assert packed_change_between(before, before).is_empty()


def test_a_pack_that_is_added_adds_all_it_holds_under_its_own_names(tmp_path):
    from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
    from engine.domain.operations.assembly.configuration_changes import packed_change_between

    _pack(tmp_path, "default")
    packed = _assembler(tmp_path).assemble()
    change = packed_change_between(
        PackedAssembly(),
        packed,
    )
    assert "default-chat" in change.profiles_added and "default/conversation" in change.flows_added
    assert "default/triage_specialist" in change.steps_added and change.profiles_removed == ()
