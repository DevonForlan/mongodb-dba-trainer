"""Mock Exam 計時的純函式：算 deadline、剩餘秒數、是否逾時。

Server 端一律用這裡的函式當唯一權威來源。前端倒數只是顯示用，reload 後一律
重新呼叫 API、由這裡重新算一次 remaining_seconds，不會因為重新整理頁面就重置時間。
"""

from datetime import datetime, timedelta, timezone

SQLITE_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_utc_naive() -> datetime:
    """目前時間（UTC，不帶 tzinfo），跟 SQLite `datetime('now')` 存的格式一致，方便直接比較。"""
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
