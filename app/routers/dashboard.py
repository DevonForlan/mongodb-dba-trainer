"""Progress Dashboard：把既有的 Weakness / Daily Review / Mock Exam / 錯題本資料
彙整成一個畫面，讓使用者打開就能一目了然目前準備進度。

這裡不重新計算任何統計邏輯，全部重用既有 router/service 的函式——
Dashboard 只是「排版」既有資料，不是另一套統計引擎。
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
        # M15：Readiness 是「使用者掌握度」，Objective Coverage 是「題庫覆蓋度」——
        # 兩個概念刻意不合併，見 app/services/readiness.py 開頭的說明。
        readiness_report = readiness.compute_readiness(conn).to_dict()
        # M19A/M19C：Practical DBA Readiness 整合題庫以外的動手做證據
        # （Command Trainer/Labs/Incident），跟上面的 Certification Readiness
        # 是兩個獨立指標，見 app/services/practical_readiness.py 開頭的說明。
        practical = practical_readiness.compute_practical_readiness(conn)
        recommendations = practical_readiness.build_recommendations(practical)
    finally:
        conn.close()

    mock_exam_history = get_mock_exam_history()[:5]

    # Objective Coverage 不是另一套新演算法——直接重用 M10/M11 就有的
    # app/services/curriculum.py 計算函式（讀 curriculum/certification_objectives.json +
    # curriculum/question_objective_map.json），Dashboard 只是把既有數字排版出來。
    objective_coverage = curriculum.compute_overall_coverage()

    # M19B：Command Trainer/Labs/Incidents 的目前狀態，直接重用各自既有的
    # list/stats 函式（command_trainer.py/lab_engine.py/incident_engine.py），
    # Dashboard 只是把既有資料多排一份摘要出來，不重新計算。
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
