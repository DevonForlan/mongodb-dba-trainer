"""共用的 pytest fixture：在 tmp_path 建一份全新的暫時 SQLite 檔案（套用
database/schema.sql），monkeypatch app.db.connection.DB_PATH 指過去。任何需要
碰 DB 的測試都用這個 fixture，確保不會動到真實的 database/trainer.db。
"""

import json
import sqlite3
from pathlib import Path

import pytest

from app.db import connection as db_connection

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def map_canonical_to_display(conn, question_id: int, displayed_options: list[str], canonical_indices: list[int]) -> list[int]:
    """M12 起 start_quiz/start_mock_exam 回傳的 options 已經洗牌，DB 原始（canonical）
    index 不再等於畫面上的 index。測試如果需要「提交正確答案」或「提交某個確定錯誤的
    選項」，不能直接拿 correct_answer_json 的原始 index 當 selected 送出，要先用選項
    文字反查在這次呈現（displayed_options）裡的實際位置。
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
