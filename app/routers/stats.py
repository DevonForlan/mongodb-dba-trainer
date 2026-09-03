"""Weakness 分析 API。

沿用既有的 `topic_stats` view 算整體正確率，另外用 quiz_session_answers /
mistake_book 補上「最近表現」與「是否重複答錯」兩個訊號，餵給
app.services.weakness 算出可解釋的 weakness_score。
"""

from fastapi import APIRouter

from app.db.connection import get_connection
from app.services.weakness import RECENT_WINDOW, classify_level, compute_weakness_score

router = APIRouter(prefix="/api/stats", tags=["stats"])


def _recent_signal(conn, topic_id: int) -> tuple[int, int]:
    """該 topic 最近 RECENT_WINDOW 次作答的 (attempted, correct)。"""
    rows = conn.execute(
        """
        SELECT qsa.is_correct
        FROM quiz_session_answers qsa
        JOIN questions q ON q.id = qsa.question_id
        WHERE q.topic_id = ?
        ORDER BY qsa.answered_at DESC
        LIMIT ?
        """,
        (topic_id, RECENT_WINDOW),
    ).fetchall()
    recent_attempted = len(rows)
    recent_correct = sum(row["is_correct"] for row in rows)
    return recent_attempted, recent_correct


def _repeat_wrong_ratio(conn, topic_id: int) -> float:
    """該 topic 已作答過的相異題目中，被重複答錯（wrong_count >= 2）的比例。"""
    distinct_attempted = conn.execute(
        """
        SELECT COUNT(DISTINCT qsa.question_id) AS n
        FROM quiz_session_answers qsa
        JOIN questions q ON q.id = qsa.question_id
        WHERE q.topic_id = ?
        """,
        (topic_id,),
    ).fetchone()["n"]
    if not distinct_attempted:
        return 0.0

    repeat_wrong = conn.execute(
        """
        SELECT COUNT(*) AS n
        FROM mistake_book mb
        JOIN questions q ON q.id = mb.question_id
        WHERE q.topic_id = ? AND mb.wrong_count >= 2
        """,
        (topic_id,),
    ).fetchone()["n"]
    return repeat_wrong / distinct_attempted


def build_topic_stats(conn) -> list[dict]:
    """回傳各 topic 的 weakness 統計，依 weakness_score 由高到低排序。

    沒有資料的 topic（weakness_score is None）排在最後面，而不是排在最前面。
    """
    rows = conn.execute(
        """
        SELECT
            ts.topic_id  AS topic_id,
            t.category   AS domain,
            ts.topic_name AS topic,
            ts.total_attempts AS attempted,
            ts.correct_attempts AS correct
        FROM topic_stats ts
        JOIN topics t ON t.id = ts.topic_id
        ORDER BY t.order_index
        """
    ).fetchall()

    results = []
    for row in rows:
        topic_id = row["topic_id"]
        attempted = row["attempted"]
        correct = row["correct"]
        incorrect = attempted - correct

        recent_attempted, recent_correct = _recent_signal(conn, topic_id)
        repeat_wrong_ratio = _repeat_wrong_ratio(conn, topic_id)

        weakness_score = compute_weakness_score(
            attempted=attempted,
            correct=correct,
            recent_attempted=recent_attempted,
            recent_correct=recent_correct,
            repeat_wrong_ratio=repeat_wrong_ratio,
        )
        level = classify_level(attempted, weakness_score)

        results.append(
            {
                "topic_id": topic_id,
                "domain": row["domain"],
                "topic": row["topic"],
                "attempted": attempted,
                "correct": correct,
                "incorrect": incorrect,
                "accuracy_rate": round(correct / attempted, 4) if attempted else None,
                "recent_accuracy_rate": (
                    round(recent_correct / recent_attempted, 4) if recent_attempted else None
                ),
                "repeat_wrong_ratio": round(repeat_wrong_ratio, 4),
                "weakness_score": weakness_score,
                "level": level,
            }
        )

    results.sort(key=lambda r: r["weakness_score"] if r["weakness_score"] is not None else -1, reverse=True)
    return results


@router.get("/topics")
def get_topic_stats():
    conn = get_connection()
    try:
        return build_topic_stats(conn)
    finally:
        conn.close()


@router.get("/weaknesses")
def get_weaknesses():
    """只回傳目前有明顯弱點的 topic（Weak 或 Moderate），依 weakness_score 由高到低排序。"""
    conn = get_connection()
    try:
        stats = build_topic_stats(conn)
        weak_topics = [s for s in stats if s["level"] in ("Weak", "Moderate")]
        return [
            {
                "topic_id": w["topic_id"],
                "domain": w["domain"],
                "topic": w["topic"],
                "weakness_score": w["weakness_score"],
            }
            for w in weak_topics
        ]
    finally:
        conn.close()
