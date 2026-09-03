"""M8 Progress Dashboard 的 DB 整合測試。

`temp_db` fixture 來自 tests/conftest.py，不會碰真實的 database/trainer.db。
Dashboard 本身不重算統計邏輯，這裡主要驗證「彙整得對不對」——跟直接呼叫
被彙整的來源函式（build_topic_stats / _due_items）比對結果是否一致。
"""

import sqlite3

from app.routers.dashboard import get_dashboard_summary
from app.routers.mock_exam import finish_mock_exam, start_mock_exam
from app.routers.quiz import AnswerRequest, StartQuizRequest, finish_quiz, start_quiz, submit_answer
from app.routers.review import _due_items
from app.routers.stats import build_topic_stats
from conftest import map_canonical_to_display


def _set_exam_profile(monkeypatch, question_count=5, time_limit_minutes=90):
    from app.routers import mock_exam

    monkeypatch.setattr(
        mock_exam,
        "load_exam_profile",
        lambda: {
            "exam_name": "Test Mock Exam",
            "question_count": question_count,
            "time_limit_minutes": time_limit_minutes,
            "language": "English",
        },
    )


def test_empty_db_shows_no_activity(temp_db):
    summary = get_dashboard_summary()

    assert summary["overall"]["total_sessions"] == 0
    assert summary["overall"]["total_answered"] == 0
    assert summary["overall"]["overall_accuracy_rate"] is None

    assert summary["daily_review"]["due_count"] == 0
    assert summary["mock_exam_history"] == []
    assert summary["mistake_book"] == {"Active": 0, "Learning": 0, "Mastered": 0}

    # 沒有作答紀錄時，全部主題都該是 Not Enough Data，不能顯示成 Strong。
    for topic in summary["weakness_overview"]:
        assert topic["level"] == "Not Enough Data"


def test_summary_includes_question_bank_size_and_objective_coverage(temp_db):
    """M14 新增：Dashboard 需要真實的 Objective Coverage 顯示在畫面上，不能瞎掰百分比。
    這兩個數字直接重用既有的 app/services/curriculum.py 計算函式與題庫實際筆數，
    不是另一套新演算法，也跟這裡的 temp_db 假資料無關（這是題庫本身的內容事實）。
    """
    summary = get_dashboard_summary()
    assert summary["question_bank_size"] == 5  # temp_db fixture 建立的 5 題假題目

    coverage = summary["objective_coverage"]
    assert coverage["total_objectives"] == 31
    assert coverage["covered_objectives"] == 31
    assert coverage["coverage_percent"] == 100.0


def test_overall_stats_reflect_finished_sessions_only(temp_db):
    result = start_quiz(StartQuizRequest(domain="Architecture", count=2))
    session_id = result["session_id"]
    questions = result["questions"]

    import json

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    correct_by_id = {
        row["id"]: row["correct_answer_json"] for row in conn.execute("SELECT id, correct_answer_json FROM questions")
    }
    q0_id = questions[0]["question_id"]
    q0_correct_display = map_canonical_to_display(
        conn, q0_id, questions[0]["options"], json.loads(correct_by_id[q0_id])
    )
    conn.close()

    submit_answer(session_id, AnswerRequest(question_id=q0_id, selected=q0_correct_display))
    submit_answer(session_id, AnswerRequest(question_id=questions[1]["question_id"], selected=[9]))  # 故意答錯（選項index根本不存在，保證是錯的）

    # 交卷前，這場 session 還不該算進 total_sessions。
    summary_before_finish = get_dashboard_summary()
    assert summary_before_finish["overall"]["total_sessions"] == 0
    assert summary_before_finish["overall"]["total_answered"] == 2

    finish_quiz(session_id)

    summary = get_dashboard_summary()
    assert summary["overall"]["total_sessions"] == 1
    assert summary["overall"]["total_answered"] == 2
    assert summary["overall"]["total_correct"] == 1
    assert summary["overall"]["overall_accuracy_rate"] == 0.5


def test_weakness_overview_matches_stats_topics_output(temp_db):
    result = start_quiz(StartQuizRequest(domain="Security", count=3))
    session_id = result["session_id"]
    for q in result["questions"]:
        submit_answer(session_id, AnswerRequest(question_id=q["question_id"], selected=[9]))  # 全部答錯

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    direct = build_topic_stats(conn)
    conn.close()

    summary = get_dashboard_summary()
    assert summary["weakness_overview"] == direct


def test_mistake_book_breakdown_counts_each_status(temp_db):
    conn = sqlite3.connect(temp_db)
    # Active: 剛答錯，streak 0
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (1, 1, 0, 0, date('now'))"
    )
    # Learning: 已經開始答對，但還沒到 Mastered 門檻
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (2, 1, 0, 1, date('now', '+3 day'))"
    )
    # Mastered: 連續答對達門檻
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (3, 1, 1, 3, date('now', '+14 day'))"
    )
    conn.commit()
    conn.close()

    summary = get_dashboard_summary()
    assert summary["mistake_book"] == {"Active": 1, "Learning": 1, "Mastered": 1}


def test_daily_review_due_count_matches_review_module(temp_db):
    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (1, 1, 0, 0, date('now'))"
    )
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (2, 1, 0, 0, date('now', '+5 day'))"  # 還沒到期
    )
    conn.commit()

    from datetime import date

    direct_due = _due_items(conn, date.today())
    conn.close()

    summary = get_dashboard_summary()
    assert summary["daily_review"]["due_count"] == len(direct_due) == 1


def test_mock_exam_history_is_included_and_capped_at_five(temp_db, monkeypatch):
    _set_exam_profile(monkeypatch, question_count=5)

    for _ in range(6):
        result = start_mock_exam()
        finish_mock_exam(result["session_id"])

    summary = get_dashboard_summary()
    assert len(summary["mock_exam_history"]) == 5
    for entry in summary["mock_exam_history"]:
        assert set(entry.keys()) == {"session_id", "date", "score", "question_count", "duration_seconds"}
