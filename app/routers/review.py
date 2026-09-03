"""Daily Review API：今天到期的複習清單、開始 Daily Review quiz session。

不重新實作一套答題流程——`/api/review/start` 直接呼叫 quiz.py 既有的
`start_quiz`（用新的 `question_ids` 抽題方式），Daily Review 的作答仍然是同一套
`/api/quiz/{id}/answer`、`/api/quiz/{id}/finish`。
"""

from datetime import date

from fastapi import APIRouter, HTTPException

from app.db.connection import get_connection
from app.routers.quiz import StartQuizRequest, start_quiz
from app.services.review_schedule import classify_mistake_status, is_due

router = APIRouter(prefix="/api/review", tags=["review"])


def _due_items(conn, today: date) -> list[dict]:
    """回傳今天到期（next_review_due <= today）的錯題清單，依到期日由舊到新排序。"""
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
    """今天需要複習的題目摘要。已經 Mastered 的題目不會出現在這裡。"""
    conn = get_connection()
    try:
        today = date.today()
        items = _due_items(conn, today)
        return {"date": today.isoformat(), "due_count": len(items), "items": items}
    finally:
        conn.close()


@router.post("/start")
def start_review():
    """開始今天的 Daily Review：抽今天到期的錯題，重用 /api/quiz/start 的既有邏輯。"""
    conn = get_connection()
    try:
        due_question_ids = [item["question_id"] for item in _due_items(conn, date.today())]
    finally:
        conn.close()

    if not due_question_ids:
        raise HTTPException(status_code=404, detail="今天沒有到期複習項目")

    return start_quiz(
        StartQuizRequest(
            question_ids=due_question_ids,
            count=len(due_question_ids),
            mode="daily_review",
            domain="Daily Review",
        )
    )
