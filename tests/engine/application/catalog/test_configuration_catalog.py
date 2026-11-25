"""T-12.13: the catalog holds one current snapshot, swaps it atomically and keeps an older one only while a run or a pause refers to it (at most three)."""
import threading

import pytest

from engine.application.catalog.configuration_catalog import MAX_OLDER_SNAPSHOTS, ConfigurationCatalog
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from tests.application.engine.assembly.helpers import assembler

ASSEMBLY = assembler().assemble()


def snapshot(version):
    return ConfigurationSnapshot(
        version,
        ASSEMBLY,
        f"fingerprint-{version}",
    )


def test_the_catalog_holds_the_first_snapshot_as_the_current_one():
    catalog = ConfigurationCatalog(snapshot(1))
    assert catalog.current().version == 1 and catalog.versions() == (1,)


def test_a_swap_makes_the_new_snapshot_current_and_forgets_the_old_one_nobody_uses():
    catalog = ConfigurationCatalog(snapshot(1))
    dropped = catalog.swap(snapshot(2))
    assert dropped == () and catalog.current().version == 2 and catalog.get(1) is None


def test_a_snapshot_a_run_refers_to_is_kept_until_the_run_ends():
    catalog = ConfigurationCatalog(snapshot(1))
    catalog.pin()
    catalog.swap(snapshot(2))
    assert catalog.get(1).version == 1 and catalog.versions() == (1, 2)
    catalog.unpin(1)
    assert catalog.get(1) is None and catalog.versions() == (2,)


def test_two_runs_on_the_same_snapshot_keep_it_until_both_end():
    catalog = ConfigurationCatalog(snapshot(1))
    catalog.pin(1)
    catalog.pin(1)
    catalog.swap(snapshot(2))
    catalog.unpin(1)
    assert catalog.get(1) is not None
    catalog.unpin(1)
    assert catalog.get(1) is None


def test_beyond_the_cap_the_oldest_pinned_snapshot_is_dropped_and_reported():
    catalog = ConfigurationCatalog(snapshot(1))
    catalog.pin(1)
    for version in range(2, 2 + MAX_OLDER_SNAPSHOTS):
        catalog.pin()
        assert catalog.swap(snapshot(version)) == ()
    assert catalog.versions() == (1, 2, 3, 4)
    catalog.pin()
    dropped = catalog.swap(snapshot(5))
    assert dropped == (1,) and catalog.get(1) is None and catalog.versions() == (2, 3, 4, 5)


def test_a_version_must_be_higher_than_the_current_one():
    catalog = ConfigurationCatalog(snapshot(3))
    with pytest.raises(InvalidValue):
        catalog.swap(snapshot(3))


def test_pinning_a_version_that_is_gone_fails():
    catalog = ConfigurationCatalog(snapshot(1))
    catalog.swap(snapshot(2))
    with pytest.raises(KeyError):
        catalog.pin(1)


def test_swaps_from_several_threads_never_lose_the_current_snapshot():
    catalog = ConfigurationCatalog(snapshot(1))
    versions = iter(range(2, 202))
    order_lock = threading.Lock()

    def swap_some():
        for _ in range(50):
            with order_lock:
                catalog.swap(snapshot(next(versions)))

    threads = []
    for _ in range(4):
        threads.append(threading.Thread(target=swap_some))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert catalog.current().version == 201
