"""M16 Practical DBA Training：對既有 `database/trainer.db` 新增
`command_trainer_attempts` / `lab_progress` 兩個資料表。

Idempotent：用 `CREATE TABLE IF NOT EXISTS`，可以重複執行。不修改、不刪除任何
既有資料表或資料列——跟 Certification Question Bank 的資料表完全分開，不會影響
165 題題庫、Weakness、Mock Exam、Mistake Book、AI Tutor 對話等既有資料。

執行：python -m app.db.migrations.m16_add_practical_lab_tables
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
