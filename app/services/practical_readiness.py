"""M19A Unified Practical DBA Readiness: combines existing data from
Certification Readiness (M15), Command Trainer (M16A), Practical Labs
(M16B/M17), Incident Simulator (M18), and the Mistake Book (M4/M5) into a
single "how capable is this person at hands-on DBA work right now" indicator.

**Never recomputes anything a source system has already calculated** — this
module only reads the outputs of existing services (`readiness.compute_readiness()`/
`command_trainer.get_stats()`/`lab_engine.list_labs()`/the `incident_attempts`
table/the `mistake_book` table) and combines them into one weighted score. This
is a separate concept from `readiness.py`'s Certification Readiness, and the
two are never merged or share weighting logic: Certification Readiness only
looks at the question bank/Mock Exam, while Practical DBA Readiness additionally
factors in whether the user has actually done hands-on work (Command Trainer/
Lab/Incident).

**Explicitly labeled: this is this trainer's own internal learning indicator —
it is not an official MongoDB certification, nor an official assessment of DBA ability.**
"""

from __future__ import annotations

import json
import sqlite3

from app.db.connection import get_connection
from app.services import command_trainer, incident_engine, lab_engine, readiness
from app.services.review_schedule import classify_mistake_status

LEVELS = ["Insufficient Evidence", "Beginner", "Developing", "Nearly Ready", "Ready"]

DISCLAIMER = (
    "This is an internal learning indicator combining your activity across this trainer's "
    "certification and practical tools. It is not an official MongoDB certification or an "
    "official assessment of your DBA ability."
)

# Weights for the 7 scoring dimensions, summing to 1.0. Certification Knowledge
# carries the highest weight (most directly tied to the exam itself); the
# remaining 6 dimensions split the rest of the weight evenly.
WEIGHTS = {
    "Certification Knowledge": 0.25,
    "Command Fluency": 0.125,
    "Practical Lab Completion": 0.125,
    "Incident Diagnosis": 0.125,
    "Corrective Action": 0.125,
    "Verification & Recovery Discipline": 0.125,
    "Weakness / Mistake Recurrence": 0.125,
}


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _certification_knowledge_dimension(conn: sqlite3.Connection) -> dict:
    report = readiness.compute_readiness(conn)
    return {
        "name": "Certification Knowledge",
        "score": report.score,
        "confidence": report.confidence,
        "detail": f"Certification Readiness level: {report.level} (score {report.score}/100).",
    }


def _command_fluency_dimension() -> dict:
    stats = command_trainer.get_stats()
    total = stats["total"]
    accuracy = stats["accuracy"] if total else 0.0
    categories_practiced = len(stats["by_category"])
    total_categories = len(command_trainer.list_categories())
    score = _clamp(accuracy * 100)
    confidence = 1.0 if total >= 20 else (0.5 if total >= 8 else (0.2 if total else 0.0))
    detail = (
        f"{total} Command Trainer attempts across {categories_practiced}/{total_categories} "
        f"categories, {round(accuracy * 100)}% accuracy."
        if total
        else "No Command Trainer attempts yet."
    )
    return {"name": "Command Fluency", "score": score, "confidence": confidence, "detail": detail}


def _lab_completion_dimension() -> dict:
    labs = lab_engine.list_labs()
    total = len(labs)
    completed = sum(1 for l in labs if l["status"] == "completed")
    score = _clamp((completed / total) * 100) if total else 0.0
    confidence = 1.0 if total and completed == total else (0.5 if completed > 0 else 0.0)
    return {
        "name": "Practical Lab Completion",
        "score": score,
        "confidence": confidence,
        "detail": f"{completed}/{total} practical labs completed.",
    }


def _fetch_resolved_incident_evaluations(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT evaluation_json FROM incident_attempts WHERE status = 'resolved' AND evaluation_json IS NOT NULL"
    ).fetchall()
    return [json.loads(r["evaluation_json"]) for r in rows]


def _criterion_pass_rate(evaluations: list[dict], criteria_names: list[str]) -> float:
    if not evaluations:
        return 0.0
    hits = 0
    for ev in evaluations:
        passed_by_name = {c["criterion"]: c["passed"] for c in ev["criteria"]}
        if all(passed_by_name.get(name, False) for name in criteria_names):
            hits += 1
    return hits / len(evaluations)


def _incident_dimensions(conn: sqlite3.Connection) -> list[dict]:
    evaluations = _fetch_resolved_incident_evaluations(conn)
    n = len(evaluations)
    total_incidents = len(incident_engine.load_incidents())
    confidence = 1.0 if n >= total_incidents else (0.5 if n > 0 else 0.0)

    diagnosis_rate = _criterion_pass_rate(evaluations, ["Diagnosis", "Evidence Gathering"])
    action_rate = _criterion_pass_rate(evaluations, ["Correct Action"])
    verify_rate = _criterion_pass_rate(evaluations, ["Verification", "Recovery"])

    def _dim(name: str, rate: float, ok_template: str) -> dict:
        return {
            "name": name,
            "score": _clamp(rate * 100),
            "confidence": confidence,
            "detail": ok_template.format(pct=round(rate * 100), n=n) if n else "No resolved incidents yet.",
        }

    return [
        _dim("Incident Diagnosis", diagnosis_rate, "{pct}% of {n} resolved incidents showed proper diagnosis (observed before acting, gathered enough evidence)."),
        _dim("Corrective Action", action_rate, "{pct}% of {n} resolved incidents used the correct corrective action."),
        _dim("Verification & Recovery Discipline", verify_rate, "{pct}% of {n} resolved incidents verified their fix and actually recovered."),
    ]


def _weakness_recurrence_dimension(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT mastered, consecutive_correct FROM mistake_book").fetchall()
    if not rows:
        return {
            "name": "Weakness / Mistake Recurrence",
            "score": 100.0,
            "confidence": 0.0,
            "detail": "No mistakes recorded yet — not enough evidence either way.",
        }
    statuses = [classify_mistake_status(bool(r["mastered"]), r["consecutive_correct"]) for r in rows]
    total = len(statuses)
    mastered = sum(1 for s in statuses if s == "Mastered")
    active = sum(1 for s in statuses if s == "Active")
    score = _clamp((mastered / total) * 100)
    confidence = 1.0 if total >= 10 else (0.5 if total >= 3 else 0.2)
    return {
        "name": "Weakness / Mistake Recurrence",
        "score": score,
        "confidence": confidence,
        "detail": f"{mastered}/{total} tracked mistakes mastered; {active} still active/recurring.",
    }


def _evidence_volume(conn: sqlite3.Connection) -> dict:
    quiz_attempts = conn.execute("SELECT COUNT(*) FROM quiz_session_answers").fetchone()[0]
    command_attempts = conn.execute("SELECT COUNT(*) FROM command_trainer_attempts").fetchone()[0]
    lab_attempts = conn.execute("SELECT COALESCE(SUM(attempt_count), 0) FROM lab_progress").fetchone()[0]
    incident_attempts_count = conn.execute("SELECT COUNT(*) FROM incident_attempts").fetchone()[0]
    total = quiz_attempts + command_attempts + lab_attempts + incident_attempts_count
    confidence_label = "High" if total >= 60 else ("Medium" if total >= 20 else "Low")
    return {
        "total_evidence_points": total,
        "quiz_attempts": quiz_attempts,
        "command_trainer_attempts": command_attempts,
        "lab_attempts": lab_attempts,
        "incident_attempts": incident_attempts_count,
        "confidence_label": confidence_label,
    }


def _base_level_index(score: float) -> int:
    if score >= 85:
        return 4  # Ready
    if score >= 70:
        return 3  # Nearly Ready
    if score >= 45:
        return 2  # Developing
    return 1  # Beginner


def compute_practical_readiness(conn: sqlite3.Connection) -> dict:
    dimensions = [
        _certification_knowledge_dimension(conn),
        _command_fluency_dimension(),
        _lab_completion_dimension(),
        *_incident_dimensions(conn),
        _weakness_recurrence_dimension(conn),
    ]
    evidence = _evidence_volume(conn)

    weighted_sum = sum(d["score"] * WEIGHTS[d["name"]] for d in dimensions)
    avg_confidence = sum(d["confidence"] for d in dimensions) / len(dimensions)

    gate_notes: list[str] = []
    if evidence["total_evidence_points"] < 15:
        level = "Insufficient Evidence"
        gate_notes.append(
            f"Only {evidence['total_evidence_points']} total activity point(s) recorded across all tools "
            "(quiz answers + Command Trainer + Lab attempts + Incident attempts) — fewer than 15, "
            "not enough evidence yet for any level."
        )
    else:
        level = LEVELS[_base_level_index(weighted_sum)]
        if avg_confidence < 0.4 and level in ("Nearly Ready", "Ready"):
            gate_notes.append(
                f"Capped at Developing — average confidence across dimensions is only {round(avg_confidence, 2)}, "
                "too low to claim a higher level even though the weighted score qualifies."
            )
            level = "Developing"
        weak_dims = [d["name"] for d in dimensions if d["confidence"] >= 0.5 and d["score"] < 40]
        if weak_dims and level in ("Nearly Ready", "Ready"):
            gate_notes.append(f"Capped at Developing — weak performance (with real evidence) in: {', '.join(weak_dims)}.")
            level = "Developing"

    strengths = [d["name"] for d in dimensions if d["confidence"] >= 0.5 and d["score"] >= 75]
    risks = [d["name"] for d in dimensions if d["confidence"] >= 0.5 and d["score"] < 50]
    evidence_gaps = [d["name"] for d in dimensions if d["confidence"] < 0.5]

    return {
        "level": level,
        "score": round(weighted_sum, 1),
        "confidence": round(avg_confidence, 2),
        "confidence_label": evidence["confidence_label"],
        "dimensions": dimensions,
        "evidence": evidence,
        "strengths": strengths,
        "risks": risks,
        "evidence_gaps": evidence_gaps,
        "gate_notes": gate_notes,
        "disclaimer": DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# M19C Personalized Next Action Engine — every recommendation comes with a
# specific "why", not a generic suggestion.
# ---------------------------------------------------------------------------

def build_recommendations(practical: dict) -> list[dict]:
    dims = {d["name"]: d for d in practical["dimensions"]}
    recs: list[dict] = []

    cert = dims["Certification Knowledge"]
    if cert["score"] < 60 or cert["confidence"] < 0.5:
        recs.append(
            {
                "action": "Practice / Daily Review",
                "href": "/index.html",
                "reason": (
                    f"Certification Knowledge is at {round(cert['score'])}/100 — "
                    f"{'confidence is still low, more attempts will sharpen this' if cert['confidence'] < 0.5 else 'below the target range'}."
                ),
            }
        )

    fluency = dims["Command Fluency"]
    if fluency["score"] < 60 or fluency["confidence"] < 0.5:
        recs.append(
            {
                "action": "Command Trainer",
                "href": "/command-trainer.html",
                "reason": f"Command Fluency is at {round(fluency['score'])}/100. {fluency['detail']}",
            }
        )

    labs = dims["Practical Lab Completion"]
    if labs["confidence"] < 0.5:
        recs.append(
            {
                "action": "Practical Labs",
                "href": "/labs.html",
                "reason": f"{labs['detail']} Hands-on lab evidence is still limited.",
            }
        )

    diagnosis = dims["Incident Diagnosis"]
    if diagnosis["confidence"] < 0.5 or diagnosis["score"] < 60:
        recs.append(
            {
                "action": "Incident Simulator",
                "href": "/incident-simulator.html",
                "reason": f"{diagnosis['detail']} Diagnosing before acting is the single biggest incident-response skill to build.",
            }
        )

    weakness = dims["Weakness / Mistake Recurrence"]
    if weakness["score"] < 60 and weakness["confidence"] >= 0.5:
        recs.append(
            {
                "action": "Weakness Review",
                "href": "/weakness.html",
                "reason": f"{weakness['detail']} Recurring mistakes are worth targeted review before moving on.",
            }
        )

    if not recs:
        recs.append(
            {
                "action": "Mock Exam",
                "href": "/mock-exam.html",
                "reason": (
                    "All tracked dimensions are performing well with reasonable confidence — "
                    "a full Mock Exam, a harder Incident, or a mixed review session is the next useful stretch."
                ),
            }
        )

    return recs[:4]
