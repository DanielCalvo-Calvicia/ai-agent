"""T-10.11: the sessions in memory, behind a lock."""
import threading

from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.domain.base_objects.session_objects.session.session import Session


def test_a_session_is_added_found_and_removed():
    registry, session = SessionRegistry(), Session.start("s1", "ann")
    assert registry.get("s1") is None
    registry.add(session)
    assert registry.get("s1") is session and registry.remove("s1") is True and registry.get("s1") is None and registry.remove("s1") is False


def test_many_threads_may_start_and_end_sessions_at_the_same_time():
    registry = SessionRegistry()

    def work(thread_number):
        for session_number in range(50):
            registry.add(Session.start(f"s{thread_number}-{session_number}", "ann"))
        for session_number in range(0, 50, 2):
            registry.remove(f"s{thread_number}-{session_number}")

    threads = []
    for thread_number in range(8):
        threads.append(threading.Thread(target=work, args=(thread_number,)))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    kept = 0
    for thread_number in range(8):
        for session_number in range(50):
            if registry.get(f"s{thread_number}-{session_number}") is not None:
                kept += 1
    assert kept == 8 * 25
