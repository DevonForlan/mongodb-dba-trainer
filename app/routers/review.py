"""Daily Review API: today's due review list, starting a Daily Review quiz session.

Doesn't reimplement its own answer flow — `/api/review/start` calls quiz.py's
existing `start_quiz` directly (using the new `question_ids` selection mode),
so Daily Review answering still goes through the same
`/api/quiz/{id}/answer` and `/api/quiz/{id}/finish`.
"""

from datetime import date

from fastapi import APIRouter, HTTPException

from app.db.connection import get_connection
from app.routers.quiz import StartQuizRequest, start_quiz
from app.services.review_schedule import classify_mistake_status, is_due

router = APIRouter(prefix="/api/review", tags=["review"])


def _due_items(conn, today: date) -> list[dict]:
    """Return mistakes due today (next_review_due <= today), sorted by due date ascending."""
    rows = conn.execute(
        """
        SELECT
            mb.question_id, mb.consecutive_correct, mb.mastered, mb.next_review_due,
            t.category AS domain, t.name AS topic
        FROM mistake_book mb
        JOIN questions q ON q.id = mb.question_id
        JOIN topics t ON t.id = q.topic_id
        WHERE mb.mastered = 0
        ORDER BY mb.next_review_due ASC
        """
    ).fetchall()

    items = []
    for row in rows:
        due_value = row["next_review_due"]
        due_date = date.fromisoformat(due_value) if due_value else None
        if not is_due(today, due_date):
            continue
        items.append(
            {
                "question_id": row["question_id"],
                "domain": row["domain"],
                "topic": row["topic"],
                "next_review_due": due_value,
                "consecutive_correct": row["consecutive_correct"],
                "status": classify_mistake_status(bool(row["mastered"]), row["consecutive_correct"]),
            }
        )
    return items


@router.get("/today")
def get_today_review():
    """Summary of questions due for review today. Already-mastered questions won't appear here."""
    conn = get_connection()
    try:
        today = date.today()
        items = _due_items(conn, today)
        return {"date": today.isoformat(), "due_count": len(items), "items": items}
    finally:
        conn.close()


@router.post("/start")
def start_review():
    """Start today's Daily Review: pull today's due mistakes, reusing /api/quiz/start's existing logic."""
    conn = get_connection()
    try:
        due_question_ids = [item["question_id"] for item in _due_items(conn, date.today())]
    finally:
        conn.close()

    if not due_question_ids:
        raise HTTPException(status_code=404, detail="There are no review items due today")

    return start_quiz(
        StartQuizRequest(
            question_ids=due_question_ids,
            count=len(due_question_ids),
            mode="daily_review",
            domain="Daily Review",
        )
    )
