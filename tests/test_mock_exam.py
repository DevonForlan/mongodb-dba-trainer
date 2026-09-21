"""DB integration tests for the M7 Mock Exam.

The `temp_db` fixture is defined in tests/conftest.py (shared with
test_dashboard.py) — it creates a brand-new temporary SQLite file under
tmp_path and monkeypatches app.db.connection.DB_PATH to point at it, so none
of these tests ever touch the real database/trainer.db. Router functions are
called directly as plain Python functions (a FastAPI route is already a
directly callable callable), so no TestClient/httpx is needed, keeping
requirements.txt minimal.
"""

import sqlite3

import pytest
from fastapi import HTTPException

from app.routers import mock_exam
from app.routers.mock_exam import (
    finish_mock_exam,
    get_config,
    get_mock_exam_history,
    get_mock_exam_review,
    get_mock_exam_status,
    start_mock_exam,
)
from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer
from conftest import map_canonical_to_display


def set_exam_profile(monkeypatch, question_count, time_limit_minutes=90):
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


def force_timed_out(db_path, session_id):
    """Change a session's time_limit_seconds to a negative number so its deadline falls in the past, simulating a timeout."""
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE quiz_sessions SET time_limit_seconds = -3600 WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()


def test_case1_mock_exam_does_not_draw_duplicate_questions(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=10)
    result = start_mock_exam()
    question_ids = [q["question_id"] for q in result["questions"]]
    assert len(question_ids) == len(set(question_ids))


def test_case2_fewer_than_configured_only_draws_available(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=100)  # far more than the question bank's 5 questions
    config = get_config()
    assert config["configured_question_count"] == 100
    assert config["available_question_count"] == 5
    assert config["actual_question_count"] == 5

    result = start_mock_exam()
    assert len(result["questions"]) == 5


def test_case3_mock_exam_answer_does_not_leak_correct_answer(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    response = submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))

    assert set(response.keys()) == {"accepted", "question_id", "answered", "answered_count", "total_count"}
    assert "correct_answer" not in response
    assert "is_correct" not in response
    assert "explanation" not in response


def test_case4_normal_quiz_still_gets_explanation_immediately(temp_db):
    result = start_quiz(StartQuizRequest(topic_ids=None, domain="Architecture", count=2))
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    response = submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))

    assert "is_correct" in response
    assert "correct_answer" in response
    assert "explanation" in response


def test_case5_mock_exam_can_change_an_already_answered_question(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))
    submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[1]))

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT selected_answer_json FROM quiz_session_answers WHERE session_id = ? AND question_id = ?",
        (session_id, question_id),
    ).fetchall()
    conn.close()

    assert len(rows) == 1  # did not turn into two rows
    assert rows[0]["selected_answer_json"] == "[1]"


def test_case6_finish_scores_correctly(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    questions = {q["question_id"]: q for q in result["questions"]}

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    correct_answers = {
        row["id"]: row["correct_answer_json"]
        for row in conn.execute("SELECT id, correct_answer_json FROM questions")
    }

    import json

    qids = list(questions.keys())
    # The first 3 questions are answered correctly, the 4th is answered wrong, and
    # the 5th is left unanswered. Since M12 the options have been shuffled, so
    # map_canonical_to_display must be used to look up which position the correct
    # answer actually falls at "in this presentation".
    for qid in qids[:3]:
        canonical_correct = json.loads(correct_answers[qid])
        display_correct = map_canonical_to_display(conn, qid, questions[qid]["options"], canonical_correct)
        submit_answer(session_id, AnswerRequest(question_id=qid, selected=display_correct))

    canonical_correct_4 = json.loads(correct_answers[qids[3]])
    display_correct_4 = map_canonical_to_display(conn, qids[3], questions[qids[3]]["options"], canonical_correct_4)
    wrong_choice = [i for i in range(2) if i not in display_correct_4] or [0]
    conn.close()
    submit_answer(session_id, AnswerRequest(question_id=qids[3], selected=wrong_choice))

    score = finish_mock_exam(session_id)
    assert score["total_questions"] == 5
    assert score["answered"] == 4
    assert score["correct"] == 3
    assert score["incorrect"] == 1
    assert score["percentage"] == 60.0


def test_case7_unanswered_count_is_correct(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    first_question_id = result["questions"][0]["question_id"]

    submit_answer(session_id, AnswerRequest(question_id=first_question_id, selected=[0]))
    score = finish_mock_exam(session_id)

    assert score["answered"] == 1
    assert score["unanswered"] == 4


def test_case8_domain_breakdown_is_correct(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    domain_by_question = {
        row["id"]: row["category"]
        for row in conn.execute(
            "SELECT q.id, t.category FROM questions q JOIN topics t ON t.id = q.topic_id"
        )
    }
    correct_by_question = {
        row["id"]: row["correct_answer_json"] for row in conn.execute("SELECT id, correct_answer_json FROM questions")
    }

    import json

    for q in result["questions"]:
        qid = q["question_id"]
        canonical_correct = json.loads(correct_by_question[qid])
        display_correct = map_canonical_to_display(conn, qid, q["options"], canonical_correct)
        # Architecture is answered all correct, Security all wrong (deliberately
        # picking an option guaranteed to be wrong). Since M12, display_correct
        # (the correct answer's actual position in this presentation) must be used
        # instead of the DB's original canonical index.
        if domain_by_question[qid] == "Architecture":
            selected = display_correct
        else:
            selected = [i for i in range(2) if i not in display_correct] or [0]
        submit_answer(session_id, AnswerRequest(question_id=qid, selected=selected))
    conn.close()

    score = finish_mock_exam(session_id)
    breakdown = {d["domain"]: d for d in score["domain_breakdown"]}

    assert breakdown["Architecture"]["correct"] == breakdown["Architecture"]["total"] == 2
    assert breakdown["Architecture"]["percentage"] == 100.0
    assert breakdown["Security"]["correct"] == 0
    assert breakdown["Security"]["total"] == 3
    assert breakdown["Security"]["percentage"] == 0.0


def test_case9_reload_does_not_reset_the_timer(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5, time_limit_minutes=90)
    result = start_mock_exam()
    session_id = result["session_id"]

    status_first = get_mock_exam_status(session_id)
    status_second = get_mock_exam_status(session_id)  # simulate the user refreshing the page

    assert status_first["deadline"] == status_second["deadline"]
    assert status_second["remaining_seconds"] <= status_first["remaining_seconds"]


def test_case10_cannot_answer_after_timeout(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    force_timed_out(temp_db, session_id)

    with pytest.raises(HTTPException) as exc_info:
        submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))
    assert exc_info.value.status_code == 409


def test_case11_timeout_auto_finalizes_the_session(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]

    force_timed_out(temp_db, session_id)

    status = get_mock_exam_status(session_id)
    assert status["finished"] is True

    conn = sqlite3.connect(temp_db)
    finished_at = conn.execute("SELECT finished_at FROM quiz_sessions WHERE id = ?", (session_id,)).fetchone()[0]
    conn.close()
    assert finished_at is not None


def test_case12_finished_exam_cannot_be_answered_again(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))
    finish_mock_exam(session_id)

    with pytest.raises(HTTPException) as exc_info:
        submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[1]))
    assert exc_info.value.status_code == 409


def test_mock_exam_review_only_available_after_finish(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]
    submit_answer(session_id, AnswerRequest(question_id=question_id, selected=[0]))

    with pytest.raises(HTTPException):
        get_mock_exam_review(session_id)

    finish_mock_exam(session_id)
    review = get_mock_exam_review(session_id)
    assert len(review["items"]) == 1
    assert review["items"][0]["question_id"] == question_id


def test_mock_exam_history_lists_finished_exams(temp_db, monkeypatch):
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    finish_mock_exam(session_id)

    history = get_mock_exam_history()
    assert len(history) == 1
    assert history[0]["session_id"] == session_id
    assert history[0]["question_count"] == 5


def test_finish_is_idempotent_and_does_not_double_count_mistake_book(temp_db, monkeypatch):
    """Calling finish twice must not cause a wrong answer's wrong_count to be double-counted."""
    set_exam_profile(monkeypatch, question_count=5)
    result = start_mock_exam()
    session_id = result["session_id"]
    question_id = result["questions"][0]["question_id"]

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    correct = conn.execute(
        "SELECT correct_answer_json FROM questions WHERE id = ?", (question_id,)
    ).fetchone()["correct_answer_json"]

    import json

    displayed_options = result["questions"][0]["options"]
    display_correct = map_canonical_to_display(conn, question_id, displayed_options, json.loads(correct))
    conn.close()
    wrong_choice = [i for i in range(2) if i not in display_correct] or [0]
    submit_answer(session_id, AnswerRequest(question_id=question_id, selected=wrong_choice))

    finish_mock_exam(session_id)
    finish_mock_exam(session_id)

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT wrong_count FROM mistake_book WHERE question_id = ?", (question_id,)).fetchone()
    conn.close()
    assert row["wrong_count"] == 1
