"""M6 Daily Review scheduling logic tests.

Only tests the pure functions in app.services.review_schedule, never touches the
DB — scheduling rules are tested separately from DB query logic, following the
principle in tests/README.md, and matching the required test strategy of
"prefer pure functions + never pollute the real trainer.db".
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

    # As streak keeps climbing, the interval stays fixed at 30 days and never keeps growing indefinitely.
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
    assert is_due(TODAY, None) is True  # never scheduled before, treated as due


def test_case9_mastered_classification():
    assert is_mastered(3) is True
    assert is_mastered(2) is False

    assert classify_mistake_status(mastered=False, consecutive_correct=0) == "Active"
    assert classify_mistake_status(mastered=False, consecutive_correct=1) == "Learning"
    assert classify_mistake_status(mastered=False, consecutive_correct=2) == "Learning"
    assert classify_mistake_status(mastered=False, consecutive_correct=3) == "Mastered"
    # A question manually marked mastered must show Mastered even if its streak hasn't reached the threshold yet.
    assert classify_mistake_status(mastered=True, consecutive_correct=0) == "Mastered"


def test_wrong_answer_always_resets_regardless_of_prior_streak():
    """After a wrong answer, no matter how high the prior streak was, it always resets to zero, and the interval is always fixed at +1 day, never extended."""
    for prior_streak in (0, 1, 2, 3, 10):
        next_due, streak = compute_next_review(TODAY, previous_consecutive_correct=prior_streak, is_correct=False)
        assert streak == 0
        assert next_due == date(2026, 8, 26)
