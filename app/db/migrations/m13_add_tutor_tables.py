"""M13 AI Tutor: adds two tables, `tutor_conversations` and `tutor_messages`,
to the existing `database/trainer.db`.

Idempotent: uses `CREATE TABLE IF NOT EXISTS` and manually checks whether the index already
exists, so this can be run more than once safely. Never modifies or deletes any existing
tables or rows.

Run: python -m app.db.migrations.m13_add_tutor_tables
"""

from app.db.connection import get_connection

_CREATE_CONVERSATIONS = """
CREATE TABLE IF NOT EXISTS tutor_conversations (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_session_id    INTEGER NOT NULL REFERENCES quiz_sessions(id),
    question_id        INTEGER NOT NULL REFERENCES questions(id),
    created_at         TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

_CREATE_MESSAGES = """
CREATE TABLE IF NOT EXISTS tutor_messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES tutor_conversations(id),
    role             TEXT NOT NULL,
    content          TEXT NOT NULL,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


def _index_exists(conn, name: str) -> bool:
    row = conn.execute("SELECT name FROM sqlite_master WHERE type = 'index' AND name = ?", (name,)).fetchone()
    return row is not None


def migrate() -> list[str]:
    applied = []
    conn = get_connection()
    try:
        before = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        conn.execute(_CREATE_CONVERSATIONS)
        conn.execute(_CREATE_MESSAGES)
        if not _index_exists(conn, "idx_tutor_conversations_session_question"):
            conn.execute(
                "CREATE UNIQUE INDEX idx_tutor_conversations_session_question "
                "ON tutor_conversations(quiz_session_id, question_id)"
            )
            applied.append("index idx_tutor_conversations_session_question")
        if "tutor_conversations" not in before:
            applied.append("table tutor_conversations")
        if "tutor_messages" not in before:
            applied.append("table tutor_messages")
        conn.commit()
    finally:
        conn.close()
    return applied


if __name__ == "__main__":
    applied = migrate()
    if applied:
        print("M13 migration applied:", ", ".join(applied))
    else:
        print("M13 migration: no changes needed (already applied).")
