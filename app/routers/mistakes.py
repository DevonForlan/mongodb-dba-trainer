"""錯題本 API。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.connection import get_connection
from app.services.review_schedule import classify_mistake_status

router = APIRouter(prefix="/api/mistakes", tags=["mistakes"])


class UpdateMistakeRequest(BaseModel):
    mastered: bool


@router.get("")
def list_mistakes():
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                mb.question_id,
                q.question_code,
                q.question_text,
                t.category AS domain,
                t.name AS topic,
                mb.wrong_count,
                mb.mastered,
                mb.consecutive_correct,
                mb.last_wrong_at,
                mb.next_review_due
            FROM mistake_book mb
            JOIN questions q ON q.id = mb.question_id
            JOIN topics t ON t.id = q.topic_id
            ORDER BY mb.mastered ASC, mb.last_wrong_at DESC
            """
        ).fetchall()
        result = []
        for row in rows:
            entry = dict(row)
            # M14：status 只是把既有的 classify_mistake_status()（M6/M8 已經在用）
            # 也套用到錯題本列表，不是新的排程/判定邏輯。
            entry["status"] = classify_mistake_status(bool(row["mastered"]), row["consecutive_correct"])
            result.append(entry)
        return result
    finally:
        conn.close()


@router.patch("/{question_id}")
def update_mistake(question_id: int, req: UpdateMistakeRequest):
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT question_id FROM mistake_book WHERE question_id = ?", (question_id,)
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="這一題不在錯題本中")

        conn.execute(
            "UPDATE mistake_book SET mastered = ?, last_reviewed_at = datetime('now') WHERE question_id = ?",
            (int(req.mastered), question_id),
        )
        conn.commit()
        return {"question_id": question_id, "mastered": req.mastered}
    finally:
        conn.close()
