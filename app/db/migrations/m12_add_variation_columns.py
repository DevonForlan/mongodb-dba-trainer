"""M12 Question Variation：對既有 `database/trainer.db` 新增兩個 nullable 欄位。

- `quiz_sessions.variation_seed`：這場 session 的 Presentation Variation 種子，NULL 代表
  M12 之前建立的舊 session，讀取時 fallback 成 canonical 呈現（不洗牌、不換 wording）。
- `mistake_book.last_variant_index`：Daily Review 用來避免連續兩次呈現同一題時用同一個
  wording variant。

Idempotent：執行前用 `PRAGMA table_info` 檢查欄位是否已存在，已存在就跳過，可以重複執行。
不刪除、不修改任何既有資料列。

執行：python -m app.db.migrations.m12_add_variation_columns
"""

from app.db.connection import get_connection


def _has_column(conn, table: str, column: str) -> bool:
    return any(row["name"] == column for row in conn.execute(f"PRAGMA table_info({table})"))


def migrate() -> list[str]:
    """回傳實際執行過的異動描述（方便呼叫端印出 log）；已存在就不會出現在清單裡。"""
    applied = []
    conn = get_connection()
    try:
        if not _has_column(conn, "quiz_sessions", "variation_seed"):
            conn.execute("ALTER TABLE quiz_sessions ADD COLUMN variation_seed INTEGER")
            applied.append("quiz_sessions.variation_seed")
        if not _has_column(conn, "mistake_book", "last_variant_index"):
            conn.execute("ALTER TABLE mistake_book ADD COLUMN last_variant_index INTEGER")
            applied.append("mistake_book.last_variant_index")
        conn.commit()
    finally:
        conn.close()
    return applied


if __name__ == "__main__":
    applied = migrate()
    if applied:
        print("M12 migration applied:", ", ".join(applied))
    else:
        print("M12 migration: no changes needed (already applied).")
