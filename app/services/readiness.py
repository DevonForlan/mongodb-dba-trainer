"""M15 Certification Readiness: a read-only, explainable internal learning-indicator engine.

**This is not an official exam score, nor a pass probability.** MongoDB does
not publish an official passing score, domain weighting, or an official
standard for "ready or not" (see the investigation notes in
`docs/certification-readiness-evidence.md`). Every signal, weight, threshold,
and gate here is a project-specific `INTERNAL_HEURISTIC`; the full design
rationale and formulas live in `docs/readiness-model.md` — read both documents
together, don't assume a number has an official basis just from reading the code.

Deliberately designed to avoid double counting:
- **Mastery** directly reuses `compute_weakness_score()` from
  `app/services/weakness.py` (the existing M5 Weakness Engine), rather than a
  separate independent "accuracy rate" calculation. Practice Accuracy /
  Domain Consistency / Weakness look like three separate things, but they're
  actually all different-granularity projections of the same
  `quiz_session_answers` data (aggregated at the topic level, at the domain
  level), so only "one" Mastery signal is computed — the same underlying data
  is never weighted three separate times.
- **Domain Consistency** is not an extra bonus signal — it's a gate
  (`_critical_weakness_gate`): if any domain with enough attempts falls into
  Weak, the final level is downgraded by one, regardless of how high the
  average Mastery score is.
- **Review Discipline** (Daily Review overdue status + accumulated Mistake
  Book mastery) is the only signal that's genuinely independent of "accuracy" —
  it measures whether the user has kept up with their own review schedule,
  not their answer-correctness rate, so it never overlaps with Mastery.
- Only four signals — Mastery / Mock Exam / Exposure / Review — feed into the
  weighted total score; Objective-level detail is only used to generate
  risks/recommendations and is never additionally folded into the total score
  (otherwise the same data would be counted three times across the topic/
  domain/objective granularities).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import date

from app.services import curriculum
from app.services.review_schedule import classify_mistake_status
from app.services.weakness import classify_level, compute_weakness_score

# ---------------------------------------------------------------------------
# Thresholds — all INTERNAL_HEURISTIC, see docs/readiness-model.md for rationale
# ---------------------------------------------------------------------------

MIN_ATTEMPTED_INSUFFICIENT = 15
"""Below this many total answered questions: classified directly as Insufficient Evidence, no score computed."""

MIN_ATTEMPTED_FOR_DEVELOPING_CEILING = 30
MIN_DOMAINS_FOR_DEVELOPING_CEILING = 5
"""If either condition isn't met: level is capped at Developing no matter how high the score is."""

MIN_MOCK_FOR_READY_CEILING = 3
"""Below this many mock exam sessions: level is capped at Nearly Ready, cannot reach Ready."""

CRITICAL_DOMAIN_MIN_SAMPLE = 5
"""A domain needs at least this many attempts before it's eligible to trigger the
critical weakness gate (too small a sample shouldn't let one or two questions
condemn an entire domain as Weak)."""

LEVELS = ["Not Ready", "Developing", "Nearly Ready", "Ready"]

READY_SCORE_THRESHOLD = 82.0
NEARLY_READY_SCORE_THRESHOLD = 62.0
DEVELOPING_SCORE_THRESHOLD = 40.0
"""Maps score to the "raw level" before any gates are applied."""

WEIGHT_MASTERY = 0.40
WEIGHT_MOCK = 0.25
WEIGHT_EXPOSURE = 0.20
WEIGHT_REVIEW = 0.15
"""Default weights for the four signals (sum to 1.0); when the Mock signal is
absent, the remaining three weights are rescaled proportionally, so the score
is never forced to zero just because no mock exam has been taken yet."""

RELEVANCE_PRIORITY = {
    "exam_objective": 3,
    "official_learning_path": 2,
    "supporting_documentation": 1,
    "NEEDS_VERIFICATION": 0,
}
"""Used only to order risks/recommendations by priority (exam_objective gaps
are worth addressing first) — does not affect any score calculation.
NEEDS_VERIFICATION is not treated as confirmed official scope."""


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


@dataclass
class DomainReadiness:
    domain: str
    attempted: int
    correct: int
    accuracy_rate: float | None
    weakness_score: float | None
    level: str  # Weak / Moderate / Strong / Not Enough Data (reuses M5's classification strings)


@dataclass
class ObjectiveReadiness:
    objective_id: str
    domain: str
    topic: str
    certification_relevance: str
    attempted: int
    correct: int
    accuracy_rate: float | None
    weakness_score: float | None
    level: str


def _fetch_topic_domain_map(conn: sqlite3.Connection) -> dict[int, str]:
    rows = conn.execute("SELECT id, category FROM topics").fetchall()
    return {row["id"]: row["category"] for row in rows}


def _fetch_all_answers(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Fetches every answer record (including question_code/topic_id) in one
    query; everything downstream is aggregated in Python to avoid N+1 queries
    from running a separate SQL round-trip per domain (10) / objective (31).
    """
    return conn.execute(
        """
        SELECT qsa.is_correct, qsa.answered_at, q.question_code, q.topic_id
        FROM quiz_session_answers qsa
        JOIN questions q ON q.id = qsa.question_id
        """
    ).fetchall()


def _domain_readiness_from_answers(
    answers: list[sqlite3.Row], topic_to_domain: dict[int, str], all_domains: list[str]
) -> list[DomainReadiness]:
    agg: dict[str, dict] = {d: {"attempted": 0, "correct": 0} for d in all_domains}
    for row in answers:
        domain = topic_to_domain.get(row["topic_id"])
        if domain is None or domain not in agg:
            continue
        agg[domain]["attempted"] += 1
        agg[domain]["correct"] += row["is_correct"]

    results = []
    for domain, counts in agg.items():
        attempted, correct = counts["attempted"], counts["correct"]
        score = compute_weakness_score(attempted=attempted, correct=correct)
        level = classify_level(attempted, score)
        results.append(
            DomainReadiness(
                domain=domain,
                attempted=attempted,
                correct=correct,
                accuracy_rate=round(correct / attempted, 4) if attempted else None,
                weakness_score=score,
                level=level,
            )
        )
    return sorted(results, key=lambda d: d.domain)


def _objective_readiness_from_answers(
    answers: list[sqlite3.Row], question_to_objective: dict[str, dict]
) -> list[ObjectiveReadiness]:
    agg: dict[str, dict] = {}
    for row in answers:
        meta = question_to_objective.get(row["question_code"])
        if meta is None or meta.get("objective_id") is None:
            continue
        oid = meta["objective_id"]
        entry = agg.setdefault(oid, {"attempted": 0, "correct": 0})
        entry["attempted"] += 1
        entry["correct"] += row["is_correct"]

    objectives = curriculum.load_objectives()
    results = []
    for obj in objectives:
        oid = obj["objective_id"]
        counts = agg.get(oid, {"attempted": 0, "correct": 0})
        attempted, correct = counts["attempted"], counts["correct"]
        score = compute_weakness_score(attempted=attempted, correct=correct)
        level = classify_level(attempted, score)
        results.append(
            ObjectiveReadiness(
                objective_id=oid,
                domain=obj["domain"],
                topic=obj["topic"],
                certification_relevance=obj["certification_relevance"],
                attempted=attempted,
                correct=correct,
                accuracy_rate=round(correct / attempted, 4) if attempted else None,
                weakness_score=score,
                level=level,
            )
        )
    return results


def _fetch_mock_exams(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT id, score_percent, finished_at
        FROM quiz_sessions
        WHERE mode = 'mock_exam' AND finished_at IS NOT NULL
        ORDER BY finished_at ASC
        """
    ).fetchall()


def _mock_exam_signal(mock_rows: list[sqlite3.Row]) -> dict:
    count = len(mock_rows)
    if count == 0:
        return {
            "count": 0,
            "recent_average": None,
            "latest_score": None,
            "trend": "No mock exams completed yet.",
            "score": None,
        }

    scores = [row["score_percent"] for row in mock_rows]
    recent = scores[-5:]
    recent_average = round(sum(recent) / len(recent), 1)
    latest_score = scores[-1]

    if count < 2:
        trend = "Only one mock exam completed — not enough data for a trend."
    else:
        half = max(1, count // 2)
        earlier_avg = sum(scores[:-half]) / max(1, len(scores[:-half])) if len(scores) > half else scores[0]
        recent_avg_for_trend = sum(scores[-half:]) / half
        delta = recent_avg_for_trend - earlier_avg
        if delta > 5:
            trend = "Improving — recent mock scores are trending up."
        elif delta < -5:
            trend = "Declining — recent mock scores are trending down."
        else:
            trend = "Stable — mock scores are consistent."

    return {"count": count, "recent_average": recent_average, "latest_score": latest_score, "trend": trend, "score": recent_average}


def _review_signal(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT mastered, consecutive_correct, next_review_due FROM mistake_book").fetchall()
    today = date.today()
    total = len(rows)
    mastered_count = 0
    overdue_count = 0
    for row in rows:
        status = classify_mistake_status(bool(row["mastered"]), row["consecutive_correct"])
        if status == "Mastered":
            mastered_count += 1
        due = row["next_review_due"]
        if due and date.fromisoformat(due) < today and status != "Mastered":
            overdue_count += 1

    if total == 0:
        return {"score": 100.0, "total_mistakes": 0, "mastered_count": 0, "overdue_count": 0, "note": "No mistakes recorded yet — nothing to review."}

    mastered_ratio = mastered_count / total
    overdue_penalty = min(60.0, overdue_count * 12.0)
    score = _clamp(40.0 + mastered_ratio * 60.0 - overdue_penalty)
    note = None
    if overdue_count > 0:
        note = f"{overdue_count} review question(s) overdue."
    return {"score": score, "total_mistakes": total, "mastered_count": mastered_count, "overdue_count": overdue_count, "note": note}


def _exposure_signal(domain_readiness: list[DomainReadiness]) -> dict:
    attempted_domains = [d for d in domain_readiness if d.attempted > 0]
    total_domains = len(domain_readiness)
    ratio = len(attempted_domains) / total_domains if total_domains else 0.0
    unattempted = [d.domain for d in domain_readiness if d.attempted == 0]
    return {"score": round(ratio * 100, 1), "domains_attempted": len(attempted_domains), "domains_total": total_domains, "unattempted_domains": unattempted}


def _confidence(total_attempted: int, domains_attempted: int, mock_count: int) -> tuple[float, str]:
    attempted_conf = min(total_attempted / 100.0, 1.0)
    domain_conf = domains_attempted / 10.0
    mock_conf = min(mock_count / 3.0, 1.0)
    confidence = round((attempted_conf + domain_conf + mock_conf) / 3.0, 2)
    if confidence >= 0.75:
        label = "High"
    elif confidence >= 0.4:
        label = "Medium"
    else:
        label = "Low"
    return confidence, label


def _weighted_score(mastery: float | None, mock: float | None, exposure: float | None, review: float | None) -> float:
    components = [
        (mastery, WEIGHT_MASTERY),
        (mock, WEIGHT_MOCK),
        (exposure, WEIGHT_EXPOSURE),
        (review, WEIGHT_REVIEW),
    ]
    available = [(v, w) for v, w in components if v is not None]
    if not available:
        return 0.0
    total_weight = sum(w for _, w in available)
    return round(sum(v * w for v, w in available) / total_weight, 1)


def _base_level_index(score: float) -> int:
    if score >= READY_SCORE_THRESHOLD:
        return 3
    if score >= NEARLY_READY_SCORE_THRESHOLD:
        return 2
    if score >= DEVELOPING_SCORE_THRESHOLD:
        return 1
    return 0


def _apply_gates(
    score: float,
    total_attempted: int,
    domains_attempted: int,
    mock_count: int,
    critical_weak_domains: list[str],
) -> tuple[str, list[str]]:
    """Returns (level, gate_notes). gate_notes explain which gate capped or
    downgraded the level, so both the UI and recommendations can explain "why"
    instead of being a black box.
    """
    notes = []
    if total_attempted < MIN_ATTEMPTED_INSUFFICIENT:
        return "Insufficient Evidence", [
            f"Fewer than {MIN_ATTEMPTED_INSUFFICIENT} questions answered so far — not enough evidence to assess readiness."
        ]

    idx = _base_level_index(score)

    if total_attempted < MIN_ATTEMPTED_FOR_DEVELOPING_CEILING or domains_attempted < MIN_DOMAINS_FOR_DEVELOPING_CEILING:
        if idx > 1:
            notes.append(
                f"Capped at Developing: fewer than {MIN_ATTEMPTED_FOR_DEVELOPING_CEILING} questions answered "
                f"or fewer than {MIN_DOMAINS_FOR_DEVELOPING_CEILING} domains attempted."
            )
        idx = min(idx, 1)

    if mock_count < MIN_MOCK_FOR_READY_CEILING:
        if idx > 2:
            notes.append(f"Capped at Nearly Ready: fewer than {MIN_MOCK_FOR_READY_CEILING} full mock exams completed.")
        idx = min(idx, 2)

    if critical_weak_domains:
        if idx > 0:
            notes.append(f"Downgraded one level: critical weak domain(s) — {', '.join(critical_weak_domains)}.")
        idx = max(0, idx - 1)

    return LEVELS[idx], notes


def _critical_weak_domains(domain_readiness: list[DomainReadiness]) -> list[str]:
    return [
        d.domain
        for d in domain_readiness
        if d.attempted >= CRITICAL_DOMAIN_MIN_SAMPLE and d.level == "Weak"
    ]


def _build_recommendations(
    domain_readiness: list[DomainReadiness],
    objective_readiness: list[ObjectiveReadiness],
    review_signal: dict,
    mock_signal: dict,
    exposure_signal: dict,
) -> list[str]:
    recs: list[str] = []

    if review_signal["overdue_count"] > 0:
        recs.append(f"Complete {review_signal['overdue_count']} overdue Daily Review question(s).")

    weak_domains = sorted(
        (d for d in domain_readiness if d.level in ("Weak", "Moderate") and d.attempted > 0),
        key=lambda d: (d.weakness_score or 0),
        reverse=True,
    )
    for d in weak_domains[:2]:
        recs.append(f"Practice {d.domain} — current accuracy {round((d.accuracy_rate or 0) * 100)}%.")

    if exposure_signal["unattempted_domains"]:
        shown = ", ".join(exposure_signal["unattempted_domains"][:3])
        recs.append(f"Attempt at least a few practice questions in: {shown}.")

    if mock_signal["count"] < MIN_MOCK_FOR_READY_CEILING:
        recs.append(f"Take a full Mock Exam under timed conditions (completed so far: {mock_signal['count']}).")

    weak_objectives = sorted(
        (o for o in objective_readiness if o.level in ("Weak", "Moderate") and o.attempted > 0),
        key=lambda o: (RELEVANCE_PRIORITY.get(o.certification_relevance, 0), o.weakness_score or 0),
        reverse=True,
    )
    for o in weak_objectives[:2]:
        recs.append(f"Revisit {o.objective_id} ({o.topic}) — {round((o.accuracy_rate or 0) * 100)}% accuracy so far.")

    return recs[:6]


def _build_checklist(
    domain_readiness: list[DomainReadiness],
    mock_signal: dict,
    review_signal: dict,
    critical_weak_domains: list[str],
) -> list[dict]:
    domains_attempted = sum(1 for d in domain_readiness if d.attempted > 0)
    return [
        {"label": "All 10 domains attempted", "done": domains_attempted == len(domain_readiness)},
        {"label": "No critical weak domain", "done": len(critical_weak_domains) == 0},
        {"label": f"At least {MIN_MOCK_FOR_READY_CEILING} full mock exams completed", "done": mock_signal["count"] >= MIN_MOCK_FOR_READY_CEILING},
        {"label": "No overdue Daily Review items", "done": review_signal["overdue_count"] == 0},
    ]


@dataclass
class ReadinessReport:
    level: str
    score: float
    confidence: float
    confidence_label: str
    signals: dict = field(default_factory=dict)
    domains: list[dict] = field(default_factory=list)
    objectives: list[dict] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    checklist: list[dict] = field(default_factory=list)
    gate_notes: list[str] = field(default_factory=list)
    disclaimer: str = (
        "Readiness is an internal learning indicator based on your study activity. "
        "It is not an official MongoDB exam score or a guarantee of passing."
    )

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "score": self.score,
            "confidence": self.confidence,
            "confidence_label": self.confidence_label,
            "signals": self.signals,
            "domains": self.domains,
            "objectives": self.objectives,
            "strengths": self.strengths,
            "risks": self.risks,
            "recommendations": self.recommendations,
            "checklist": self.checklist,
            "gate_notes": self.gate_notes,
            "disclaimer": self.disclaimer,
        }


def compute_readiness(conn: sqlite3.Connection) -> ReadinessReport:
    all_domains = sorted({row["category"] for row in conn.execute("SELECT DISTINCT category FROM topics")})
    topic_to_domain = _fetch_topic_domain_map(conn)
    answers = _fetch_all_answers(conn)
    total_attempted = len(answers)

    domain_readiness = _domain_readiness_from_answers(answers, topic_to_domain, all_domains)

    all_questions = curriculum.load_all_questions()
    objective_readiness = _objective_readiness_from_answers(answers, all_questions)

    mock_rows = _fetch_mock_exams(conn)
    mock_signal = _mock_exam_signal(mock_rows)
    review_signal = _review_signal(conn)
    exposure_signal = _exposure_signal(domain_readiness)

    mastery_values = [d.weakness_score for d in domain_readiness if d.weakness_score is not None]
    # Mastery = 100 - average weakness_score (a higher weakness_score means weaker, so this inverts it into a mastery measure).
    mastery_score = round(100.0 - (sum(mastery_values) / len(mastery_values)), 1) if mastery_values else None

    score = _weighted_score(mastery_score, mock_signal["score"], exposure_signal["score"], review_signal["score"])
    score = _clamp(score)

    domains_attempted = exposure_signal["domains_attempted"]
    critical_weak = _critical_weak_domains(domain_readiness)
    level, gate_notes = _apply_gates(score, total_attempted, domains_attempted, mock_signal["count"], critical_weak)

    confidence, confidence_label = _confidence(total_attempted, domains_attempted, mock_signal["count"])

    strengths = [d.domain for d in domain_readiness if d.level == "Strong"]
    risks = list(critical_weak) + [d.domain for d in domain_readiness if d.level in ("Weak", "Moderate") and d.domain not in critical_weak]
    risks = risks[:5]

    recommendations = _build_recommendations(domain_readiness, objective_readiness, review_signal, mock_signal, exposure_signal)
    checklist = _build_checklist(domain_readiness, mock_signal, review_signal, critical_weak)

    return ReadinessReport(
        level=level,
        score=score,
        confidence=confidence,
        confidence_label=confidence_label,
        signals={
            "mastery": {"score": mastery_score, "weight": WEIGHT_MASTERY},
            "mock_exam": {**mock_signal, "weight": WEIGHT_MOCK},
            "exposure": {**exposure_signal, "weight": WEIGHT_EXPOSURE},
            "review": {**review_signal, "weight": WEIGHT_REVIEW},
            "total_attempted": total_attempted,
        },
        domains=[vars(d) for d in domain_readiness],
        objectives=[vars(o) for o in objective_readiness],
        strengths=strengths,
        risks=risks,
        recommendations=recommendations,
        checklist=checklist,
        gate_notes=gate_notes,
    )
