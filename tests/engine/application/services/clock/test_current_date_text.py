"""T-10.5: the date the system prompt carries (the format of `now_text` of the old `support/clock.py`)."""
from datetime import datetime, timedelta, timezone

from engine.application.services.clock.current_date_text import CurrentDateText
from tests.application.fakes import FakeClock


def test_the_format_is_day_date_time_and_offset():
    clock = FakeClock(datetime(
        2026,
        9,
        21,
        14,
        3,
        tzinfo=timezone(timedelta(hours=2)),
    ))
    assert CurrentDateText(clock).now_text() == "Monday, 2026-09-21, 14:03 (UTC+02:00)"


def test_a_negative_offset_and_utc():
    assert CurrentDateText(FakeClock(datetime(
        2026,
        1,
        5,
        9,
        30,
        tzinfo=timezone(timedelta(hours=-5, minutes=-30)),
    ))).now_text() == "Monday, 2026-01-05, 09:30 (UTC-05:30)"
    assert CurrentDateText(FakeClock(datetime(
        2026,
        1,
        5,
        9,
        30,
        tzinfo=timezone.utc,
    ))).now_text() == "Monday, 2026-01-05, 09:30 (UTC+00:00)"


def test_it_follows_the_clock():
    clock = FakeClock(datetime(2026, 9, 21, 23, 59, tzinfo=timezone.utc))
    text = CurrentDateText(clock)
    clock.advance(120)
    assert text.now_text() == "Tuesday, 2026-09-22, 00:01 (UTC+00:00)"
