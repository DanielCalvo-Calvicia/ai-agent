"""T-10.12: the clock, the ids and the random numbers of the machine."""
import re
import time
from datetime import datetime

from engine.infrastructure.outbound.clock.system_clock import SystemClock
from engine.infrastructure.outbound.ids.uuid_ids import UuidIds
from engine.infrastructure.outbound.random.system_random import SystemRandom


def test_the_clock_gives_a_date_with_its_zone_a_clock_that_never_goes_back_and_nanoseconds():
    clock = SystemClock()
    assert isinstance(
        clock.now(),
        datetime,
    ) and clock.now().tzinfo is not None
    first = clock.monotonic()
    assert clock.monotonic() >= first and abs(clock.time_ns() - time.time_ns()) < 5_000_000_000


def test_the_clock_really_waits():
    clock = SystemClock()
    began = time.monotonic()
    clock.sleep(0.05)
    assert time.monotonic() - began >= 0.04


def test_the_ids_have_the_formats_of_the_old_service_and_are_never_repeated():
    ids = UuidIds()
    assert re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        ids.new_session_id(),
    )
    assert re.fullmatch(
        r"[0-9a-f]{32}",
        ids.new_pause_id(),
    ) and re.fullmatch(
        r"[0-9a-f]{32}",
        ids.new_trace_id(),
    ) and re.fullmatch(
        r"[0-9a-f]{12}",
        ids.new_request_id(),
    )
    assert len({ids.new_pause_id() for _ in range(200)}) == 200


def test_a_seed_gives_the_same_numbers_and_no_seed_gives_a_free_generator():
    random = SystemRandom()
    assert random.generator(7).random() == random.generator(7).random() and random.generator(7).random() != random.generator(8).random()
    assert random.generator().random() != random.generator().random()
    assert random.generator(0).random() == random.generator(0).random()
