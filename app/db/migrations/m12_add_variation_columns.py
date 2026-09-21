"""M12 Question Variation: adds two nullable columns to the existing `database/trainer.db`.

- `quiz_sessions.variation_seed`: the Presentation Variation seed for this session. NULL means
  the session was created before M12, so on read we fall back to the canonical presentation
  (no shuffling, no wording swap).
- `mistake_book.last_variant_index`: used by Daily Review to avoid showing the same wording
  variant twice in a row for the same question.

Idempotent: checks with `PRAGMA table_info` before adding a column and skips it if it already
exists, so this can be run more than once safely. Never deletes or modifies existing rows.

Run: python -m app.db.migrations.m12_add_variation_columns
"""

from app.db.connection import get_connection


def _has_column(conn, table: str, column: str) -> bool:
    return any(row["name"] == column for row in conn.execute(f"PRAGMA table_info({table})"))


def migrate() -> list[str]:
    """Returns descriptions of the changes actually applied (so callers can log them); anything already present is left out of the list."""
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
