"""M18 Incident Simulator：對既有 `database/trainer.db` 新增
`incident_attempts` 一個資料表。

Idempotent：用 `CREATE TABLE IF NOT EXISTS`，可以重複執行。不修改、不刪除任何
既有資料表或資料列——跟 Certification Question Bank、Command Trainer、
Lab Framework 的資料表完全分開。

執行：python -m app.db.migrations.m18_add_incident_attempts_table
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
