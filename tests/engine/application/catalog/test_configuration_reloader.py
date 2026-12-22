"""T-12.13: a reload assembles the files again; a result that can serve is the next snapshot with its change, anything else leaves the old snapshot and says why."""
from engine.application.catalog.reload_status import ReloadStatus
from tests.engine.application.catalog.helpers import copy_of_resources


def test_a_changed_profile_file_gives_the_next_snapshot_with_the_change(tmp_path):
    copy = copy_of_resources(tmp_path)
    before = copy.service.current()
    copy.edit_profile("chat", models="claude_mixed")
    outcome = copy.service.reload()
    assert outcome.status == ReloadStatus.SWAPPED and outcome.version == before.version + 1
    assert outcome.change.profiles_changed == ("chat",) and outcome.change.profiles_added == () and outcome.change.profiles_removed == ()
    assert copy.service.version() == 2 and copy.service.current().fingerprint != before.fingerprint
    assert copy.service.current().assembly.hashes.hash_of("chat") != before.assembly.hashes.hash_of("chat")


def test_nothing_changed_swaps_nothing(tmp_path):
    copy = copy_of_resources(tmp_path)
    outcome = copy.service.reload()
    assert outcome.status == ReloadStatus.UNCHANGED and outcome.version == 1 and copy.service.version() == 1


def test_a_broken_default_profile_is_refused_and_the_old_snapshot_stays(tmp_path):
    copy = copy_of_resources(tmp_path)
    before = copy.service.current()
    copy.write_profile_text("default", "{ this is not json")
    outcome = copy.service.reload()
    assert outcome.status == ReloadStatus.REFUSED and outcome.version == 1
    assert "default" in outcome.reason
    assert copy.service.current() is before


def test_another_profile_with_a_problem_is_disabled_and_the_rest_serve(tmp_path):
    copy = copy_of_resources(tmp_path)
    copy.write_profile_text("chat", "{ broken")
    outcome = copy.service.reload()
    assert outcome.status == ReloadStatus.SWAPPED and outcome.change.profiles_removed == ("chat",)
    profiles = copy.service.current().assembly.configuration.profiles
    assert "chat" not in profiles and "default" in profiles


def test_a_run_that_began_before_the_reload_keeps_its_snapshot(tmp_path):
    copy = copy_of_resources(tmp_path)
    running = copy.catalog.pin()
    copy.edit_profile("chat", models="claude_mixed")
    copy.service.reload()
    assert copy.catalog.get(running.version) is running and copy.service.version() == 2
    copy.catalog.unpin(running.version)
    assert copy.catalog.get(1) is None


# ---- the packs (T-15.4, ADR-025) -------------------------------------------------------------------------------------------------------------

def _with_packs(tmp_path, pack_names):
    """The service of a copy of the old `resources/`, with a packs folder next to it that holds a copy for each name."""
    import shutil

    from composition_root.dependencies.engine.catalog_dependencies import new_configuration_service
    from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
    from engine.application.assembly.pack_assembler import PackAssembler
    from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
    from tests.engine.application.catalog.helpers import REAL_RESOURCES
    from tests.support.fakes import FakeSettings

    copy = copy_of_resources(tmp_path)
    packs_folder = tmp_path / "packs"
    for pack_name in pack_names:
        shutil.copytree(
            REAL_RESOURCES,
            packs_folder / pack_name,
        )
    packs = PackAssembler(
        PackConfigSource(
            str(packs_folder),
            FakeSettings(),
        ),
        new_known_names(),
        FakeSettings(),
    )
    service = new_configuration_service(
        copy.assembler,
        copy.source,
        copy.catalog,
        None,
        packs,
    )
    return copy, packs_folder, service


def test_with_no_packs_folder_the_reload_is_the_old_one(tmp_path):
    copy = copy_of_resources(tmp_path)
    from composition_root.dependencies.engine.catalog_dependencies import new_configuration_service
    from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
    from engine.application.assembly.pack_assembler import PackAssembler
    from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
    from tests.support.fakes import FakeSettings

    packs = PackAssembler(
        PackConfigSource(
            str(tmp_path / "packs"),
            FakeSettings(),
        ),
        new_known_names(),
        FakeSettings(),
    )
    service = new_configuration_service(
        copy.assembler,
        copy.source,
        copy.catalog,
        None,
        packs,
    )
    copy.edit_profile("chat", models="claude_mixed")
    assert service.reloader.reload().status == ReloadStatus.SWAPPED


def test_a_broken_pack_refuses_the_reload_and_the_old_snapshot_stays(tmp_path):
    copy, packs_folder, service = _with_packs(tmp_path, ["default", "extra"])
    before = service.current()
    (packs_folder / "extra" / "profiles" / "chat.json").write_text("{ broken", encoding="utf-8")
    copy.edit_profile("chat", models="claude_mixed")
    outcome = service.reloader.reload()
    assert outcome.status == ReloadStatus.REFUSED and outcome.version == 1
    assert "packs/extra/profiles/chat" in outcome.reason
    assert service.current() is before


def test_a_missing_default_pack_refuses_the_reload(tmp_path):
    copy, packs_folder, service = _with_packs(tmp_path, ["extra"])
    copy.edit_profile("chat", models="claude_mixed")
    outcome = service.reloader.reload()
    assert outcome.status == ReloadStatus.REFUSED
    assert "default" in outcome.reason


def test_good_packs_do_not_stop_a_reload(tmp_path):
    copy, packs_folder, service = _with_packs(tmp_path, ["default", "extra"])
    copy.edit_profile("chat", models="claude_mixed")
    outcome = service.reloader.reload()
    assert outcome.status == ReloadStatus.SWAPPED


def test_the_first_reload_with_packs_moves_the_service_to_them_and_the_next_ones_follow_the_change_by_public_name(tmp_path):
    copy, packs_folder, service = _with_packs(tmp_path, ["default", "extra"])
    assert service.current().packed is None
    moved = service.reloader.reload()
    assert moved.status == ReloadStatus.SWAPPED and moved.version == 2
    snapshot = service.current()
    assert snapshot.packed is not None and snapshot.packed.pack_names == ["default", "extra"]
    assert "extra-chat" in moved.change.profiles_added
    assert service.reloader.reload().status == ReloadStatus.UNCHANGED
    import json

    profile_file = packs_folder / "extra" / "profiles" / "chat.json"
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    profile["models"] = "claude_mixed"
    profile_file.write_text(
        json.dumps(profile),
        encoding="utf-8",
    )
    changed = service.reloader.reload()
    assert changed.status == ReloadStatus.SWAPPED and changed.version == 3
    assert changed.change.profiles_changed == ("extra-chat",)


def test_the_snapshot_the_runtime_reads_holds_a_configuration_per_pack(tmp_path):
    from engine.application.mappers.inbound.configuration.configuration_mappers import description_of, snapshot_dto_of

    copy, packs_folder, service = _with_packs(tmp_path, ["default", "extra"])
    service.reloader.reload()
    snapshot = service.current()
    dto = snapshot_dto_of(snapshot)
    assert sorted(dto.packs) == ["default", "extra"]
    assert dto.packs["extra"].profile_hashes["chat"] == snapshot.packed.assemblies["extra"].hashes.hash_of("chat")
    description = description_of(snapshot)
    assert "extra-chat" in description.profiles and "extra/conversation" in description.flows and "chat" not in description.profiles
