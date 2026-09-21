"""Progress Dashboard: rolls up existing Weakness / Daily Review / Mock Exam / mistake
book data into a single view, so the user can see their overall prep progress at a glance.

No statistics are recomputed here — everything reuses existing router/service
functions. The dashboard just "lays out" existing data; it is not a separate
stats engine.
"""

from datetime import date

from fastapi import APIRouter

from app.db.connection import get_connection
from app.routers.mock_exam import get_mock_exam_history
from app.routers.review import _due_items
from app.routers.stats import build_topic_stats
from app.services import command_trainer, curriculum, incident_engine, lab_engine, practical_readiness, readiness
from app.services.review_schedule import classify_mistake_status

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _overall_stats(conn) -> dict:
    row = conn.execute(
        "SELECT COUNT(*) AS total_answered, COALESCE(SUM(is_correct), 0) AS total_correct FROM quiz_session_answers"
    ).fetchone()
    total_answered = row["total_answered"]
    total_correct = row["total_correct"]

    total_sessions = conn.execute(
        "SELECT COUNT(*) AS n FROM quiz_sessions WHERE finished_at IS NOT NULL"
    ).fetchone()["n"]

    return {
        "total_sessions": total_sessions,
        "total_answered": total_answered,
        "total_correct": total_correct,
        "overall_accuracy_rate": round(total_correct / total_answered, 4) if total_answered else None,
    }


def _mistake_book_breakdown(conn) -> dict:
    rows = conn.execute("SELECT mastered, consecutive_correct FROM mistake_book").fetchall()
    counts = {"Active": 0, "Learning": 0, "Mastered": 0}
    for row in rows:
        status = classify_mistake_status(bool(row["mastered"]), row["consecutive_correct"])
        counts[status] += 1
    return counts


@router.get("/summary")
def get_dashboard_summary():
    conn = get_connection()
    try:
        overall = _overall_stats(conn)
        weakness_overview = build_topic_stats(conn)
        today = date.today()
        due_items = _due_items(conn, today)
        mistake_breakdown = _mistake_book_breakdown(conn)
        question_bank_size = conn.execute(
            "SELECT COUNT(*) AS n FROM questions WHERE is_active = 1"
        ).fetchone()["n"]
        # M15: Readiness measures "how well the user has mastered the material",
        # while Objective Coverage measures "how much of the material the question
        # bank covers" — these two concepts are deliberately kept separate, see the
        # notes at the top of app/services/readiness.py.
        readiness_report = readiness.compute_readiness(conn).to_dict()
        # M19A/M19C: Practical DBA Readiness folds in hands-on evidence outside the
        # question bank (Command Trainer/Labs/Incident) — it's a separate metric from
        # the Certification Readiness above, see the notes at the top of
        # app/services/practical_readiness.py.
        practical = practical_readiness.compute_practical_readiness(conn)
        recommendations = practical_readiness.build_recommendations(practical)
    finally:
        conn.close()

    mock_exam_history = get_mock_exam_history()[:5]

    # Objective Coverage isn't a new algorithm — it directly reuses the M10/M11
    # app/services/curriculum.py computation (reading
    # curriculum/certification_objectives.json + curriculum/question_objective_map.json);
    # the dashboard just lays out the existing numbers.
    objective_coverage = curriculum.compute_overall_coverage()

    # M19B: current status of Command Trainer/Labs/Incidents, reusing each one's
    # existing list/stats functions (command_trainer.py/lab_engine.py/incident_engine.py) —
    # the dashboard just assembles another summary from existing data, no recomputation.
    command_trainer_stats = command_trainer.get_stats()
    labs_summary = lab_engine.list_labs()
    incidents_summary = incident_engine.list_incidents()

    return {
        "overall": overall,
        "weakness_overview": weakness_overview,
        "readiness": readiness_report,
        "practical_readiness": practical,
        "recommendations": recommendations,
        "daily_review": {
            "date": today.isoformat(),
            "due_count": len(due_items),
        },
        "mistake_book": mistake_breakdown,
        "mock_exam_history": mock_exam_history,
        "question_bank_size": question_bank_size,
        "objective_coverage": objective_coverage,
        "command_trainer": command_trainer_stats,
        "labs": labs_summary,
        "incidents": incidents_summary,
    }
