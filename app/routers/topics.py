"""Domain / Topic 查詢 API。"""

from fastapi import APIRouter

from app.db.connection import get_connection

router = APIRouter(prefix="/api", tags=["topics"])


@router.get("/domains")
def list_domains():
    """列出所有 domain（topics.category）與可用題數，供 Quiz 選擇畫面使用。

    LEFT JOIN（M10 起）：題庫擴充（M11+）前，新增的 Domain 底下可能暫時 0 題，
    但仍應該讓 Domain 本身可被發現（question_count = 0），而不是因為 INNER JOIN
    直接從清單裡消失。既有 6 個 Domain 目前都有題目，行為不變。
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
