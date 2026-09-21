"""Pure functions for mock exam timing: computing the deadline, remaining seconds, and whether time is up.

The server side always treats the functions here as the single source of
truth. The frontend countdown is display-only — after a reload, it always
calls the API again and has remaining_seconds recomputed here, so refreshing
the page never resets the clock.
"""

from datetime import datetime, timedelta, timezone

SQLITE_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_utc_naive() -> datetime:
    """Current time (UTC, no tzinfo), matching the format SQLite `datetime('now')` stores, so they can be compared directly."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_sqlite_datetime(value: str) -> datetime:
    return datetime.strptime(value, SQLITE_DATETIME_FORMAT)


def compute_deadline(started_at: datetime, time_limit_seconds: int) -> datetime:
    return started_at + timedelta(seconds=time_limit_seconds)


def remaining_seconds(started_at: datetime, time_limit_seconds: int, now: datetime) -> int:
    delta = (compute_deadline(started_at, time_limit_seconds) - now).total_seconds()
    return max(0, int(delta))


def is_timed_out(started_at: datetime, time_limit_seconds: int, now: datetime) -> bool:
    return now >= compute_deadline(started_at, time_limit_seconds)
