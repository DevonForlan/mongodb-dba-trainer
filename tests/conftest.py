"""Shared pytest fixture: creates a brand-new temporary SQLite file under tmp_path
(applying database/schema.sql), and monkeypatches app.db.connection.DB_PATH to
point at it. Any test that needs to touch the DB uses this fixture, to make sure
the real database/trainer.db is never touched.
"""

import json
import sqlite3
from pathlib import Path

import pytest

from app.db import connection as db_connection

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def map_canonical_to_display(conn, question_id: int, displayed_options: list[str], canonical_indices: list[int]) -> list[int]:
    """Since M12, the options returned by start_quiz/start_mock_exam have already been
    shuffled, so the DB's original (canonical) index no longer matches the on-screen
    index. If a test needs to "submit the correct answer" or "submit a known-wrong
    option", it can't just send the raw index from correct_answer_json as `selected` —
    it must first look up the option text's actual position in this presentation
    (displayed_options).
    """
    row = conn.execute("SELECT options_json FROM questions WHERE id = ?", (question_id,)).fetchone()
    canonical_options = json.loads(row["options_json"])
    texts = [canonical_options[i] for i in canonical_indices]
    return [displayed_options.index(t) for t in texts]


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_trainer.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    conn.execute(
        "INSERT INTO topics (code, name, category, order_index) VALUES ('T-ARCH', 'Architecture Topic', 'Architecture', 1)"
    )
    conn.execute(
        "INSERT INTO topics (code, name, category, order_index) VALUES ('T-SEC', 'Security Topic', 'Security', 2)"
    )
    arch_id = conn.execute("SELECT id FROM topics WHERE code = 'T-ARCH'").fetchone()[0]
    sec_id = conn.execute("SELECT id FROM topics WHERE code = 'T-SEC'").fetchone()[0]

    questions = [
        ("Q-ARCH-1", arch_id, "[0]"),
        ("Q-ARCH-2", arch_id, "[1]"),
        ("Q-SEC-1", sec_id, "[0]"),
        ("Q-SEC-2", sec_id, "[1]"),
        ("Q-SEC-3", sec_id, "[0]"),
    ]
    for code, topic_id, correct_json in questions:
        conn.execute(
            """
            INSERT INTO questions (question_code, topic_id, question_text, options_json, correct_answer_json, explanation)
            VALUES (?, ?, ?, '["A","B"]', ?, 'why')
            """,
            (code, topic_id, f"question {code}", correct_json),
        )
    conn.commit()
    conn.close()

    monkeypatch.setattr(db_connection, "DB_PATH", db_path)
    return db_path
