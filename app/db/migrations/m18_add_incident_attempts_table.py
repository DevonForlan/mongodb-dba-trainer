"""M18 Incident Simulator: adds one table, `incident_attempts`, to the existing
`database/trainer.db`.

Idempotent: uses `CREATE TABLE IF NOT EXISTS`, so this can be run more than once safely.
Never modifies or deletes any existing tables or rows — completely separate from the
certification question bank, command trainer, and lab framework tables.

Run: python -m app.db.migrations.m18_add_incident_attempts_table
"""

from app.db.connection import get_connection

_CREATE_INCIDENT_ATTEMPTS = """
CREATE TABLE IF NOT EXISTS incident_attempts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id      TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'in_progress',
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at      TEXT,
    timeline_json    TEXT NOT NULL DEFAULT '[]',
    evaluation_json  TEXT
)
"""


def migrate() -> list[str]:
    applied = []
    conn = get_connection()
    try:
        before = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        conn.execute(_CREATE_INCIDENT_ATTEMPTS)
        if "incident_attempts" not in before:
            applied.append("table incident_attempts")
        conn.commit()
    finally:
        conn.close()
    return applied


if __name__ == "__main__":
    applied = migrate()
    if applied:
        print("M18 migration applied:", ", ".join(applied))
    else:
        print("M18 migration: no changes needed (already applied).")
