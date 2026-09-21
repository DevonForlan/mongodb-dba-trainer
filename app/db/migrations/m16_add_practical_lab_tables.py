"""M16 Practical DBA Training: adds two tables, `command_trainer_attempts` and
`lab_progress`, to the existing `database/trainer.db`.

Idempotent: uses `CREATE TABLE IF NOT EXISTS`, so this can be run more than once safely.
Never modifies or deletes any existing tables or rows — these tables are completely
separate from the certification question bank tables, so they don't touch the existing
165-question bank, weakness stats, mock exam, mistake book, or AI tutor conversation data.

Run: python -m app.db.migrations.m16_add_practical_lab_tables
"""

from app.db.connection import get_connection

_CREATE_COMMAND_TRAINER_ATTEMPTS = """
CREATE TABLE IF NOT EXISTS command_trainer_attempts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    scenario_id   TEXT NOT NULL,
    category      TEXT NOT NULL,
    is_correct    INTEGER NOT NULL,
    answered_at   TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

_CREATE_LAB_PROGRESS = """
CREATE TABLE IF NOT EXISTS lab_progress (
    lab_id           TEXT PRIMARY KEY,
    status           TEXT NOT NULL DEFAULT 'not_started',
    attempt_count    INTEGER NOT NULL DEFAULT 0,
    last_attempt_at  TEXT,
    completed_at     TEXT
)
"""


def migrate() -> list[str]:
    applied = []
    conn = get_connection()
    try:
        before = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        conn.execute(_CREATE_COMMAND_TRAINER_ATTEMPTS)
        conn.execute(_CREATE_LAB_PROGRESS)
        if "command_trainer_attempts" not in before:
            applied.append("table command_trainer_attempts")
        if "lab_progress" not in before:
            applied.append("table lab_progress")
        conn.commit()
    finally:
        conn.close()
    return applied


if __name__ == "__main__":
    applied = migrate()
    if applied:
        print("M16 migration applied:", ", ".join(applied))
    else:
        print("M16 migration: no changes needed (already applied).")
