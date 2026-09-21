"""Weakness score calculation logic: pure functions, no DB access, so they're easy to test in isolation.

weakness_score (0-100, higher means weaker) is made up of three signals:

1. Overall accuracy — the most basic performance indicator.
2. Recent performance (recent accuracy) — the accuracy over the last
   RECENT_WINDOW attempts, so the score reflects "recently improved" or
   "recently regressed" rather than just a flat average from the beginning.
3. Whether the same topic's questions are being missed repeatedly
   (repeat_wrong_ratio) — missing the same question two or more times
   indicates a persistent misunderstanding of a concept, not a one-off slip.

A sample-size confidence factor is then applied: the fewer questions answered,
the more the score converges toward a neutral value (NEUTRAL_PRIOR), so
answering just 1 question wrong doesn't immediately get classified as the
highest level of weakness.
"""

MIN_SAMPLES_FOR_CONFIDENCE = 8
"""Only once answered questions reach this threshold is the computed score
fully trusted (roughly the volume of one full practice session)."""

RECENT_WINDOW = 5
"""How many recent attempts count as "recent performance"."""

NEUTRAL_PRIOR = 50.0
"""The neutral assumption when the sample is insufficient: doesn't assume the user is strong, nor that they're weak."""

OVERALL_WEIGHT = 0.6
RECENT_WEIGHT = 0.4
REPEAT_WRONG_MAX_BONUS = 20.0
"""Maximum extra points added when every question in the same topic has been repeatedly missed."""

WEAK_THRESHOLD = 60
MODERATE_THRESHOLD = 35


def compute_weakness_score(
    attempted: int,
    correct: int,
    recent_attempted: int = 0,
    recent_correct: int = 0,
    repeat_wrong_ratio: float = 0.0,
) -> float | None:
    """Returns a weakness_score from 0-100; returns None when attempted == 0 (meaning there's no data to compute from)."""
    if attempted <= 0:
        return None

    accuracy = correct / attempted
    overall_weakness = (1 - accuracy) * 100

    if recent_attempted > 0:
        recent_accuracy = recent_correct / recent_attempted
        recent_weakness = (1 - recent_accuracy) * 100
    else:
        recent_weakness = overall_weakness

    blended = OVERALL_WEIGHT * overall_weakness + RECENT_WEIGHT * recent_weakness
    blended += repeat_wrong_ratio * REPEAT_WRONG_MAX_BONUS
    blended = min(blended, 100.0)

    confidence = min(attempted / MIN_SAMPLES_FOR_CONFIDENCE, 1.0)
    score = confidence * blended + (1 - confidence) * NEUTRAL_PRIOR

    return round(max(0.0, min(100.0, score)), 1)


def classify_level(attempted: int, weakness_score: float | None) -> str:
    """Classification corresponding to weakness_score: Weak / Moderate / Strong / Not Enough Data.

    attempted == 0 (or a missing score) is always Not Enough Data, and must never be classified as Strong.
    """
    if attempted <= 0 or weakness_score is None:
        return "Not Enough Data"
    if weakness_score >= WEAK_THRESHOLD:
        return "Weak"
    if weakness_score >= MODERATE_THRESHOLD:
        return "Moderate"
    return "Strong"
