"""M7 Mock Exam timing logic tests: only tests the pure functions in
app.services.exam_timing, never touches the DB."""

from datetime import datetime

from app.services.exam_timing import compute_deadline, is_timed_out, remaining_seconds

STARTED = datetime(2026, 8, 25, 10, 0, 0)
TIME_LIMIT = 90 * 60  # 90 minutes


def test_deadline_is_started_at_plus_time_limit():
    assert compute_deadline(STARTED, TIME_LIMIT) == datetime(2026, 8, 25, 11, 30, 0)


def test_remaining_seconds_counts_down():
    now = datetime(2026, 8, 25, 10, 30, 0)  # 30 minutes have passed
    assert remaining_seconds(STARTED, TIME_LIMIT, now) == 60 * 60


def test_remaining_seconds_never_negative():
    now = datetime(2026, 8, 25, 13, 0, 0)  # well past the time limit already
    assert remaining_seconds(STARTED, TIME_LIMIT, now) == 0


def test_reload_before_deadline_is_not_timed_out():
    now = datetime(2026, 8, 25, 11, 29, 59)
    assert is_timed_out(STARTED, TIME_LIMIT, now) is False


def test_reload_after_deadline_is_timed_out():
    now = datetime(2026, 8, 25, 11, 30, 1)
    assert is_timed_out(STARTED, TIME_LIMIT, now) is True


def test_reload_does_not_reset_the_clock():
    """With the same started_at, recomputing at different points in time should
    only ever depend on elapsed time — this is the core guarantee that "reload
    never resets the clock": the deadline is always computed from started_at,
    never from the moment of the call.
    """
    first_check = remaining_seconds(STARTED, TIME_LIMIT, datetime(2026, 8, 25, 10, 10, 0))
    second_check_after_reload = remaining_seconds(STARTED, TIME_LIMIT, datetime(2026, 8, 25, 10, 10, 0))
    assert first_check == second_check_after_reload == 80 * 60
