"""M7 Mock Exam 計時邏輯測試：只測 app.services.exam_timing 的純函式，不碰 DB。"""

from datetime import datetime

from app.services.exam_timing import compute_deadline, is_timed_out, remaining_seconds

STARTED = datetime(2026, 8, 25, 10, 0, 0)
TIME_LIMIT = 90 * 60  # 90 分鐘


def test_deadline_is_started_at_plus_time_limit():
    assert compute_deadline(STARTED, TIME_LIMIT) == datetime(2026, 8, 25, 11, 30, 0)


def test_remaining_seconds_counts_down():
    now = datetime(2026, 8, 25, 10, 30, 0)  # 過了 30 分鐘
    assert remaining_seconds(STARTED, TIME_LIMIT, now) == 60 * 60


def test_remaining_seconds_never_negative():
    now = datetime(2026, 8, 25, 13, 0, 0)  # 早就超過時限
    assert remaining_seconds(STARTED, TIME_LIMIT, now) == 0


def test_reload_before_deadline_is_not_timed_out():
    now = datetime(2026, 8, 25, 11, 29, 59)
    assert is_timed_out(STARTED, TIME_LIMIT, now) is False


def test_reload_after_deadline_is_timed_out():
    now = datetime(2026, 8, 25, 11, 30, 1)
    assert is_timed_out(STARTED, TIME_LIMIT, now) is True


def test_reload_does_not_reset_the_clock():
    """同一個 started_at，不同時間點重新計算，結果應該只跟經過時間有關——
    這就是「reload 不會重置計時」的核心保證：deadline 永遠從 started_at 算，不是從呼叫當下算。
    """
    first_check = remaining_seconds(STARTED, TIME_LIMIT, datetime(2026, 8, 25, 10, 10, 0))
    second_check_after_reload = remaining_seconds(STARTED, TIME_LIMIT, datetime(2026, 8, 25, 10, 10, 0))
    assert first_check == second_check_after_reload == 80 * 60
