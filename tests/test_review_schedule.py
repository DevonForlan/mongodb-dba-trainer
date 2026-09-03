"""M6 Daily Review 排程邏輯測試。

只測 app.services.review_schedule 的純函式，不碰 DB —— 排程規則跟 DB 查詢邏輯
分開測試，符合 tests/README.md 的原則，也符合這次要求的「優先用純函式 + 不污染
真實 trainer.db」的測試策略。
"""

from datetime import date

from app.services.review_schedule import (
    classify_mistake_status,
    compute_next_review,
    is_due,
    is_mastered,
)

TODAY = date(2026, 8, 25)


def test_case1_wrong_answer_is_plus_one_day():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=0, is_correct=False)
    assert next_due == date(2026, 8, 26)
    assert streak == 0


def test_case2_first_correct_is_plus_three_days():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=0, is_correct=True)
    assert next_due == date(2026, 8, 28)
    assert streak == 1


def test_case3_second_consecutive_correct_is_plus_seven_days():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=1, is_correct=True)
    assert next_due == date(2026, 9, 1)
    assert streak == 2


def test_case4_third_consecutive_correct_is_plus_fourteen_days():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=2, is_correct=True)
    assert next_due == date(2026, 9, 8)
    assert streak == 3


def test_case5_higher_streak_is_plus_thirty_days():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=3, is_correct=True)
    assert next_due == date(2026, 9, 24)
    assert streak == 4

    # streak 再往上，間隔仍然固定 30 天，不會無限拉長。
    next_due_2, streak_2 = compute_next_review(TODAY, previous_consecutive_correct=10, is_correct=True)
    assert next_due_2 == date(2026, 9, 24)
    assert streak_2 == 11


def test_case6_wrong_after_streak_resets_and_is_plus_one_day():
    next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=5, is_correct=False)
    assert next_due == date(2026, 8, 26)
    assert streak == 0


def test_case7_future_due_date_should_not_enter_daily_review():
    assert is_due(TODAY, date(2026, 8, 26)) is False


def test_case8_due_today_or_earlier_must_enter_daily_review():
    assert is_due(TODAY, date(2026, 8, 25)) is True
    assert is_due(TODAY, date(2026, 8, 24)) is True
    assert is_due(TODAY, None) is True  # 從未排程過，視為到期


def test_case9_mastered_classification():
    assert is_mastered(3) is True
    assert is_mastered(2) is False

    assert classify_mistake_status(mastered=False, consecutive_correct=0) == "Active"
    assert classify_mistake_status(mastered=False, consecutive_correct=1) == "Learning"
    assert classify_mistake_status(mastered=False, consecutive_correct=2) == "Learning"
    assert classify_mistake_status(mastered=False, consecutive_correct=3) == "Mastered"
    # 手動標記 mastered 的題目，即使 streak 還沒到門檻，也要顯示 Mastered。
    assert classify_mistake_status(mastered=True, consecutive_correct=0) == "Mastered"


def test_wrong_answer_always_resets_regardless_of_prior_streak():
    """答錯後不管先前 streak 多高，一律歸零，且間隔固定是 +1 天，不會被拉長。"""
    for prior_streak in (0, 1, 2, 3, 10):
        next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=prior_streak, is_correct=False)
        assert streak == 0
        assert next_due == date(2026, 8, 26)
