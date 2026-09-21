"""Daily Review scheduling logic: pure functions, no DB access, so they're easy to test in isolation.

Simple, transparent spaced repetition (not SM-2, not the Anki algorithm, no ML):

- Wrong answer: regardless of the previous streak, consecutive_correct resets
  to zero, and the next review is always due in +1 day.
- Correct answer: consecutive_correct + 1, and the new streak determines the
  next review interval:
    1st consecutive correct -> +3 days
    2nd consecutive correct -> +7 days
    3rd consecutive correct -> +14 days (also counts as Mastered)
    4th and beyond -> +30 days

The mistake status (Active / Learning / Mastered) is also derived from
consecutive_correct and the mastered flag, rather than storing a separate
status-string column, so the two pieces of data can never contradict each other.
"""

from datetime import date, timedelta

WRONG_INTERVAL_DAYS = 1

CORRECT_INTERVAL_DAYS_BY_STREAK = {
    1: 3,
    2: 7,
    3: 14,
}
CORRECT_INTERVAL_DAYS_BEYOND = 30
"""Once the streak exceeds the stages listed in the table above, this fixed interval is used."""

MASTERED_STREAK_THRESHOLD = 3
"""Once consecutive correct answers reach this count, it's considered Mastered."""


def next_review_after_wrong(today: date) -> tuple[date, int]:
    """(next_review_due, new consecutive_correct) after a wrong answer: always today+1 day, streak reset to zero."""
    return today + timedelta(days=WRONG_INTERVAL_DAYS), 0


def next_review_after_correct(today: date, previous_consecutive_correct: int) -> tuple[date, int]:
    """(next_review_due, new consecutive_correct) after a correct answer."""
    new_streak = previous_consecutive_correct + 1
    interval_days = CORRECT_INTERVAL_DAYS_BY_STREAK.get(new_streak, CORRECT_INTERVAL_DAYS_BEYOND)
    return today + timedelta(days=interval_days), new_streak


def compute_next_review(today: date, previous_consecutive_correct: int, is_correct: bool) -> tuple[date, int]:
    """Computes the updated schedule from this answer's result: returns (next_review_due, new_consecutive_correct)."""
    if is_correct:
        return next_review_after_correct(today, previous_consecutive_correct)
    return next_review_after_wrong(today)


def is_due(today: date, next_review_due: date | None) -> bool:
    """Whether next_review_due has passed (<= today). Never having been scheduled (None) always counts as due."""
    if next_review_due is None:
        return True
    return next_review_due <= today


def is_mastered(consecutive_correct: int) -> bool:
    return consecutive_correct >= MASTERED_STREAK_THRESHOLD


def classify_mistake_status(mastered: bool, consecutive_correct: int) -> str:
    """Three states — Active / Learning / Mastered — for UI display.

    - Mastered: manually flagged as mastered, or the consecutive-correct streak hit the threshold.
    - Learning: not yet Mastered, but has started answering correctly (streak > 0).
    - Active: just answered wrong, or still consistently answering wrong recently (streak == 0 and not flagged mastered).
    """
    if mastered or is_mastered(consecutive_correct):
        return "Mastered"
    if consecutive_correct > 0:
        return "Learning"
    return "Active"
