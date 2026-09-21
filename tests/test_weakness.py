"""Core logic tests for the M5 Weakness Engine.

Only tests the pure functions in app.services.weakness, never touches the
DB/HTTP — scoring logic is tested separately from DB query logic, following
the principle in tests/README.md.
"""

from app.services.weakness import classify_level, compute_weakness_score


def test_case1_mostly_correct_is_low_weakness():
    """8 correct out of 10 questions should be a lower weakness (not Weak)."""
    score = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    assert score is not None
    assert score < 40
    assert classify_level(10, score) in ("Strong", "Moderate")


def test_case2_mostly_wrong_is_clearly_higher_weakness():
    """3 correct out of 10 questions should have weakness clearly higher than the "mostly correct" case."""
    low_score = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    high_score = compute_weakness_score(attempted=10, correct=3, recent_attempted=10, recent_correct=3)
    assert high_score > low_score
    assert classify_level(10, high_score) == "Weak"


def test_case3_single_wrong_answer_is_not_maximum_weakness():
    """Only 1 question, answered wrong, must not directly be judged a 100-point (highest level) weakness."""
    score = compute_weakness_score(attempted=1, correct=0, recent_attempted=1, recent_correct=0)
    assert score is not None
    assert score < 100

    # With insufficient samples, the score should be closer to the neutral value than a case with the same "all wrong" but a sufficient sample size — not equally extreme.
    confident_all_wrong = compute_weakness_score(attempted=10, correct=0, recent_attempted=10, recent_correct=0)
    assert score < confident_all_wrong


def test_case4_zero_attempts_is_not_enough_data_not_strong():
    """0 answered questions must be Not Enough Data, never shown as Strong."""
    score = compute_weakness_score(attempted=0, correct=0)
    assert score is None
    level = classify_level(0, score)
    assert level == "Not Enough Data"
    assert level != "Strong"


def test_case5_lower_accuracy_topic_has_higher_weakness_score():
    """Topic A has 30% accuracy, Topic B has 80% accuracy — A's weakness_score must be higher than B's."""
    score_a = compute_weakness_score(attempted=10, correct=3, recent_attempted=10, recent_correct=3)
    score_b = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    assert score_a > score_b


def test_perfect_score_with_enough_samples_is_strong():
    score = compute_weakness_score(attempted=10, correct=10, recent_attempted=10, recent_correct=10)
    assert score == 0.0
    assert classify_level(10, score) == "Strong"


def test_repeat_wrong_increases_weakness_score():
    """With the same accuracy, a topic where the same question is repeatedly answered wrong should score higher."""
    without_repeat = compute_weakness_score(
        attempted=10, correct=5, recent_attempted=10, recent_correct=5, repeat_wrong_ratio=0.0
    )
    with_repeat = compute_weakness_score(
        attempted=10, correct=5, recent_attempted=10, recent_correct=5, repeat_wrong_ratio=1.0
    )
    assert with_repeat > without_repeat


def test_recent_performance_shifts_score_within_same_overall_accuracy():
    """With the same overall accuracy, if recent performance has gotten worse, the score should be higher (weaker)."""
    recently_improved = compute_weakness_score(attempted=10, correct=5, recent_attempted=5, recent_correct=5)
    recently_worse = compute_weakness_score(attempted=10, correct=5, recent_attempted=5, recent_correct=0)
    assert recently_worse > recently_improved


def test_low_sample_score_is_pulled_toward_neutral_prior():
    """With very few samples, the score should be pulled toward the neutral value (50), rather than showing the raw 0 or 100 directly."""
    one_wrong = compute_weakness_score(attempted=1, correct=0)
    one_correct = compute_weakness_score(attempted=1, correct=1)
    assert 0 < one_wrong < 100
    assert 0 < one_correct < 100
    # With only 1 question, the sample is too small — neither extreme result should be judged the strongest or weakest level.
    assert classify_level(1, one_wrong) not in ("Weak", "Strong", "Not Enough Data")
    assert classify_level(1, one_correct) not in ("Weak", "Strong", "Not Enough Data")
