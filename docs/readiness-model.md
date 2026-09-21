# Readiness Model (M15)

**This document explains the design rationale behind every signal, weight,
confidence level, gate, and downgrade rule in `app/services/readiness.py`. The
code itself explains "what," not "why" — this document is where the "why" lives.**

Before reading this document, read
[`certification-readiness-evidence.md`](certification-readiness-evidence.md)
first: MongoDB does not publish an official passing score, domain weighting, or
any official criteria for "readiness." Because of that, **every number below is
an `INTERNAL_HEURISTIC`** (a heuristic rule defined internally by this project),
**not an official formula**, and must not be read as "MongoDB says you need to
hit this score to pass."

## Core principle: Coverage / Exposure / Mastery are three different things

- **Coverage (question bank coverage)**: how many of the 31 official objectives
  in `curriculum/certification_objectives.json` have at least one question
  mapped to them. This is a property of the question bank itself, unrelated to
  user performance, and it continues to be shown in the Dashboard KPI card
  (`app/services/curriculum.py`, present since M10/M11).
- **Exposure**: how many domains/objectives the user has actually attempted
  (regardless of correctness — it only checks whether they've been attempted at
  all).
- **Mastery**: within the scope the user has attempted, whether performance has
  been consistently good.

The Readiness Engine only handles the latter two (Exposure, Mastery) — it never
treats Coverage as a source of the user's score. 100% Coverage only means the
question bank itself is complete; it says nothing about whether the user has
actually learned the material.

## The four signals that feed into the weighted score

| Signal | Weight | Data source | Description |
|---|---|---|---|
| **Mastery** | 40% | Reuses `compute_weakness_score()` from `app/services/weakness.py` | A weakness_score is computed per domain, then averaged across "domains the user has attempted," and converted to `100 - average weakness_score`. **No accuracy is recomputed separately** — this is essentially Practice Accuracy, just derived through the existing Weakness Engine |
| **Mock Exam** | 25% | `quiz_sessions` (`mode='mock_exam' AND finished_at IS NOT NULL`) | Average score across up to the last 5 sessions. With fewer than 3 sessions, this signal is still included in the score calculation (it doesn't disappear entirely), but the "Mock Exam Ceiling Gate" below caps the level at Nearly Ready |
| **Exposure** | 20% | Number of domains attempted / 10 | Purely "how many domains have been touched," regardless of correctness |
| **Review Discipline** | 15% | `mistake_book` (mastered ratio + overdue count) | The only signal that's independent of "accuracy" — it measures whether the user is keeping up with their own review schedule |

The four weights sum to 1.0;
`tests/test_readiness.py::test_review_signal_and_mastery_signal_are_independent`
verifies this.

### Why aren't Practice Accuracy / Domain Consistency / Weakness / Mistake Book each weighted independently?

Because they're almost entirely **different projections of the same underlying
`quiz_session_answers` data**:

- Practice Accuracy = overall accuracy
- Domain Consistency = accuracy grouped by domain
- Weakness (the existing M5 engine) = accuracy grouped by topic, layered with
  "recent performance" and "repeated wrong answers"
- The Mistake Book's "repeat wrong answer count" = the same `repeat_wrong_ratio`
  data already used by the Weakness Engine

If all four of these were each weighted as independent signals, the same
underlying fact — "how many questions you got right" — would end up being
counted three or four times, inflating or deflating the total score (effectively
multiplying one factor's weight by three or four without realizing it).

**The fix**: keep only a single "Mastery" signal (using the existing Weakness
Engine formula, aggregated at the domain level), and turn domain consistency
from a "bonus factor" into a "gate" (see the Critical Weakness Gate below) — this
way, "one domain is especially weak" only affects the level once (as a
downgrade), rather than simultaneously dragging down the Mastery score, the
Domain Consistency score, and the Weakness score all at once. The Mistake Book's
role has also been redefined to be purely about "review discipline" (how much is
overdue, how high the mastered ratio is), completely decoupled from accuracy —
only then does it qualify as a genuinely independent fourth signal.

## Confidence

```
attempted_confidence = min(total questions attempted / 100, 1.0)
domain_confidence     = number of domains attempted / 10
mock_confidence        = min(number of Mock Exam sessions / 3, 1.0)

confidence = (attempted_confidence + domain_confidence + mock_confidence) / 3
```

`confidence >= 0.75` → High, `>= 0.4` → Medium, otherwise → Low. The three
sub-signals each represent "is there enough volume," "is there enough breadth,"
and "is there real mock-exam experience" — again, all INTERNAL_HEURISTIC.

## Gates (not bonuses — thresholds/downgrades)

The order in which gates are applied (`app/services/readiness.py::_apply_gates`):

1. **Insufficient Evidence floor**: fewer than 15 total questions attempted →
   directly determined to be `Insufficient Evidence`, and the level derived from
   the score is not computed at all (the score itself is still computed, but the
   level is overridden).
2. **Minimum Evidence Gate**: fewer than 30 total questions attempted, or fewer
   than 5 domains attempted → the level is capped at `Developing`, regardless of
   how high the score is.
3. **Mock Exam Ceiling Gate**: fewer than 3 Mock Exam sessions → the level is
   capped at `Nearly Ready`, and cannot reach `Ready` (without mock-exam
   evidence, the tool can't claim you're "ready").
4. **Critical Weakness Gate**: if any domain with attempted volume ≥ 5
   questions is judged `Weak` by the Weakness Engine → the level is downgraded
   by one tier (`Ready`→`Nearly Ready`, `Nearly Ready`→`Developing`, ...),
   regardless of how well other domains perform. This is deliberately designed
   so that a single weak domain can't be masked by a strong overall average:
   even at 90% overall accuracy, if one domain is at 40%, the level cannot be
   Ready.

## Level thresholds

Raw score (before gates are applied):

```
score >= 82   → Ready
score >= 62   → Nearly Ready
score >= 40   → Developing
score <  40   → Not Ready
```

The final displayed level is only determined after applying the 4 gates above.
The `gate_notes` field explicitly lists which gate(s) affected the level this
time — it's not a black box.

## Objective-level results and Certification Relevance Weight

Attempted/correct at the objective level also reuses
`compute_weakness_score()` (the same formula, just grouped by `objective_id`
instead), so "got 1 question right out of 1 attempt = 100% accuracy" is never
treated as a high-confidence Strong result — this is the sample-size confidence
decay already built into the Weakness Engine
(`MIN_SAMPLES_FOR_CONFIDENCE`), and doesn't need a separate implementation.

`certification_relevance` (`exam_objective` > `official_learning_path` >
`supporting_documentation` > `NEEDS_VERIFICATION`) is **only used to prioritize
which weak objective should be surfaced first in risks/recommendations** — it
has no effect whatsoever on any score calculation. An objective tagged
`NEEDS_VERIFICATION`, even if listed as a risk, is never treated as "guaranteed
to be on the exam" — the UI faithfully shows its `certification_relevance` as
Unverified.

Objective-level results are **not** additionally folded back into the total
score — the total score only uses domain-level Mastery, to avoid the same
underlying data being counted three times across the Topic/Domain/Objective
granularities.

## Recommendation generation logic

All recommendations are generated from actually computed signals — none are
canned text:

1. Overdue reviews exist → "Complete N overdue Daily Review question(s)."
2. The 1-2 weakest domains (Weak/Moderate and attempted) → "Practice {domain} —
   current accuracy {X}%."
3. Domains never attempted at all → "Attempt at least a few practice questions
   in: {list}."
4. Fewer than 3 Mock Exam sessions → "Take a full Mock Exam under timed
   conditions."
5. The 1-2 weakest objectives (prioritized by certification_relevance) →
   "Revisit {objective_id} ({topic}) — {X}% accuracy so far."

Up to 6 items are shown, ordered by severity.

## Checklist

```
✓/✗ All 10 domains attempted
✓/✗ No critical weak domain
✓/✗ At least 3 full mock exams completed
✓/✗ No overdue Daily Review items
```

All four items are computed from existing data and displayed separately from
level/score — so even if the level is capped by some gate, the checklist can
still clearly show which item is still missing.
