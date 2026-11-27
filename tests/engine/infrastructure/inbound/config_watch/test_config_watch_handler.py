"""T-12.13: the watcher reloads when the fingerprint of the source changes, once per change, and never stops on a failure."""
import time

from engine.application.catalog.reload_status import ReloadStatus
from engine.infrastructure.inbound.config_watch.config_watch_handler import ConfigWatchHandler
from tests.engine.application.catalog.helpers import copy_of_resources


class FailingSource:
    def fingerprint(self):
        raise OSError("disk gone")


def test_nothing_is_reloaded_while_the_files_do_not_change(tmp_path):
    copy = copy_of_resources(tmp_path)
    watcher = ConfigWatchHandler(copy.source, copy.service)
    assert watcher.check_once() is False and copy.service.version() == 1


def test_a_changed_file_is_reloaded_once(tmp_path):
    copy = copy_of_resources(tmp_path)
    watcher = ConfigWatchHandler(copy.source, copy.service)
    copy.edit_profile("chat", models="claude_sonnet")
    assert watcher.check_once() is True and copy.service.version() == 2
    assert watcher.check_once() is False and copy.service.version() == 2


def test_a_broken_file_is_tried_once_and_the_old_snapshot_serves(tmp_path):
    copy = copy_of_resources(tmp_path)
    watcher = ConfigWatchHandler(copy.source, copy.service)
    copy.write_profile_text("default", "{ broken")
    assert watcher.check_once() is True
    assert copy.service.version() == 1 and "default" in copy.service.current().assembly.configuration.profiles
    assert watcher.check_once() is False


def test_a_failure_of_the_source_is_logged_and_the_watcher_goes_on(tmp_path):
    copy = copy_of_resources(tmp_path)
    watcher = ConfigWatchHandler(
        FailingSource(),
        copy.service,
    )
    assert watcher.check_once() is False


def test_it_starts_and_stops_its_thread(tmp_path):
    copy = copy_of_resources(tmp_path)
    watcher = ConfigWatchHandler(
        copy.source,
        copy.service,
        interval_seconds=0.05,
    )
    watcher.start()
    copy.edit_profile("chat", models="claude_sonnet")
    for _ in range(100):
        if copy.service.version() == 2:
            break
        time.sleep(0.05)
    watcher.stop()
    assert copy.service.version() == 2


def test_the_reload_status_names():
    assert [status.value for status in ReloadStatus] == ["swapped", "unchanged", "refused"]
