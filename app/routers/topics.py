"""Domain / Topic lookup API."""

from fastapi import APIRouter

from app.db.connection import get_connection

router = APIRouter(prefix="/api", tags=["topics"])


@router.get("/domains")
def list_domains():
    """List every domain (topics.category) with its available question count, for the Quiz selection screen.

    LEFT JOIN (since M10): before the question bank expansion (M11+), a newly
    added Domain might temporarily have 0 questions, but it should still be
    discoverable (question_count = 0) rather than disappearing from the list
    entirely under an INNER JOIN. All 6 existing Domains currently have
    questions, so behavior is unchanged.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT t.category AS domain, COUNT(CASE WHEN q.is_active = 1 THEN q.id END) AS question_count
            FROM topics t
            LEFT JOIN questions q ON q.topic_id = t.id
            GROUP BY t.category
            ORDER BY MIN(t.order_index)
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/topics")
def list_topics():
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, code, name, category, description, order_index FROM topics ORDER BY order_index"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
