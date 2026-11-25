"""T-12.13: a reload assembles the files again; a result that can serve is the next snapshot with its change, anything else leaves the old snapshot and says why."""
from engine.application.catalog.reload_status import ReloadStatus
from tests.engine.application.catalog.helpers import copy_of_resources


def test_a_changed_profile_file_gives_the_next_snapshot_with_the_change(tmp_path):
    copy = copy_of_resources(tmp_path)
    before = copy.service.current()
    copy.edit_profile("chat", models="claude_sonnet")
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
    copy.edit_profile("chat", models="claude_sonnet")
    copy.service.reload()
    assert copy.catalog.get(running.version) is running and copy.service.version() == 2
    copy.catalog.unpin(running.version)
    assert copy.catalog.get(1) is None
