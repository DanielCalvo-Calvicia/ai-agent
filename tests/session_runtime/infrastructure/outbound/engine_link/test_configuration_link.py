"""T-12.18: the runtime reads the current configuration snapshot of the engine through its own port, and keeps one while a run or a question refers to it."""
import pytest

from composition_root.containers.session_runtime.engine_link_container import configuration_link
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from tests.engine.application.catalog.helpers import copy_of_resources


def test_the_current_snapshot_is_the_runtimes_own_plain_data_with_the_configuration_and_the_hashes(tmp_path):
    copy = copy_of_resources(tmp_path)
    port = configuration_link(copy.service)
    snapshot = port.current()
    assert isinstance(port, ConfigurationPort) and isinstance(snapshot, ConfigurationSnapshotDTO)
    assert snapshot.version == 1 and "default" in snapshot.configuration.profiles
    for name in snapshot.configuration.profiles:
        assert snapshot.profile_hashes[name] == copy.service.current().assembly.hashes.hash_of(name) and len(snapshot.profile_hashes[name]) == 64
    assert set(snapshot.prompt_overrides) == set(snapshot.configuration.profiles)


def test_a_reload_gives_the_next_snapshot_to_the_next_reader_and_a_pinned_one_stays(tmp_path):
    copy = copy_of_resources(tmp_path)
    port = configuration_link(copy.service)
    held = port.pin()
    copy.edit_profile("chat", models="claude_sonnet")
    copy.service.reload()
    assert port.current().version == 2 and port.snapshot(1) is not None and port.snapshot(1).version == held.version
    assert port.current().profile_hashes["chat"] != held.profile_hashes["chat"]
    port.unpin(1)
    assert port.snapshot(1) is None and port.snapshot(2).version == 2


def test_pinning_a_version_that_is_gone_fails_and_an_unknown_one_is_none(tmp_path):
    copy = copy_of_resources(tmp_path)
    port = configuration_link(copy.service)
    copy.edit_profile("chat", models="claude_sonnet")
    copy.service.reload()
    with pytest.raises(KeyError):
        port.pin(1)
    assert port.snapshot(7) is None
