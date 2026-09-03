"""V1.1 Random Practice：抽題方式改成 random（跨 domain），但完全沿用既有的
quiz session / answer / mistake_book / weakness / readiness / variation 流程，
不是第二套 quiz engine——這些測試專門驗證「沿用」這件事本身。
"""

from app.routers.dashboard import get_dashboard_summary
from app.routers.quiz import AnswerRequest, StartQuizRequest, finish_quiz, start_quiz, submit_answer
from app.routers.readiness import get_readiness
from app.routers.stats import get_weaknesses
from tests.conftest import map_canonical_to_display


def test_random_practice_requires_no_domain(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=3))
    assert r["domain"] == "Random Practice"
    assert len(r["questions"]) == 3


def test_random_practice_pulls_across_domains(temp_db):
    # temp_db fixture 有 Architecture(2 題) + Security(3 題) = 5 題全題庫。
    r = start_quiz(StartQuizRequest(random=True, count=5))
    domains = {q["domain"] for q in r["questions"]}
    assert domains == {"Architecture", "Security"}


def test_random_practice_no_duplicate_question_id_in_one_session(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=5))
    ids = [q["question_id"] for q in r["questions"]]
    assert len(ids) == len(set(ids))


def test_random_practice_requested_count_over_available_is_capped(temp_db):
    # 題庫總共只有 5 題，要求 50 題要安全限制在可用題數以內，不能報錯也不能灌水。
    r = start_quiz(StartQuizRequest(random=True, count=50))
    assert len(r["questions"]) == 5
    ids = [q["question_id"] for q in r["questions"]]
    assert len(ids) == len(set(ids))


def test_random_practice_session_mode_defaults_to_practice(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=2))
    import sqlite3

    from app.db.connection import get_connection

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT mode, topic_id FROM quiz_sessions WHERE id = ?", (r["session_id"],)
        ).fetchone()
    finally:
        conn.close()
    assert row["mode"] == "practice"
    assert row["topic_id"] is None  # 跨 domain，不綁單一 topic


def test_random_practice_answer_persists_and_finishes(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=2))
    from app.db.connection import get_connection

    conn = get_connection()
    try:
        for q in r["questions"]:
            correct = map_canonical_to_display(conn, q["question_id"], q["options"], [0])
            submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=correct))
    finally:
        conn.close()

    result = finish_quiz(r["session_id"])
    assert result["total_questions"] == 2


def test_random_practice_mistake_book_integration(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=1))
    q = r["questions"][0]
    submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=[999]))  # 故意答錯

    from app.routers.mistakes import list_mistakes

    rows = list_mistakes()
    assert any(row["question_id"] == q["question_id"] for row in rows)


def test_random_practice_weakness_integration(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=5))
    from app.db.connection import get_connection

    conn = get_connection()
    try:
        for q in r["questions"]:
            submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=[999]))
    finally:
        conn.close()

    weaknesses = get_weaknesses()
    assert isinstance(weaknesses, list)
    # 全部答錯，橫跨 Architecture/Security 兩個 domain，兩者都應該被既有的
    # weakness 統計判定成 Weak（沿用同一套 topic 層級統計，不是為 random 開一套新邏輯）。
    domains_seen = {row["domain"] for row in weaknesses}
    assert domains_seen == {"Architecture", "Security"}


def test_random_practice_readiness_integration_does_not_error(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=2))
    submit_answer(r["session_id"], AnswerRequest(question_id=r["questions"][0]["question_id"], selected=[0]))
    finish_quiz(r["session_id"])

    # Readiness 目前只認 mock_exam session，這裡只驗證 random practice 的既有資料
    # 不會讓 readiness 端點壞掉（沿用既有邏輯、不需要為 random 特別處理）。
    result = get_readiness()
    assert "readiness_score" in result or isinstance(result, dict)


def test_random_practice_dashboard_integration(temp_db):
    r = start_quiz(StartQuizRequest(random=True, count=2))
    submit_answer(r["session_id"], AnswerRequest(question_id=r["questions"][0]["question_id"], selected=[0]))
    finish_quiz(r["session_id"])

    summary = get_dashboard_summary()
    assert isinstance(summary, dict)


def test_random_practice_variation_and_shuffle_compatible(temp_db):
    # variation_seed 有寫進 quiz_sessions，且用同一套 build_presentation 產生呈現
    # 順序——跟 by-domain practice 共用同一段程式碼，這裡確認欄位存在且答案仍可對上。
    r = start_quiz(StartQuizRequest(random=True, count=1))
    q = r["questions"][0]
    assert "options" in q and len(q["options"]) >= 2

    from app.db.connection import get_connection

    import json

    conn = get_connection()
    try:
        session_row = conn.execute(
            "SELECT variation_seed FROM quiz_sessions WHERE id = ?", (r["session_id"],)
        ).fetchone()
        assert session_row["variation_seed"] is not None
        canonical_correct = json.loads(
            conn.execute(
                "SELECT correct_answer_json FROM questions WHERE id = ?", (q["question_id"],)
            ).fetchone()["correct_answer_json"]
        )
        correct = map_canonical_to_display(conn, q["question_id"], q["options"], canonical_correct)
    finally:
        conn.close()

    resp = submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=correct))
    assert resp["is_correct"] is True


def test_random_practice_missing_all_selectors_still_errors(temp_db):
    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        start_quiz(StartQuizRequest())
    assert exc_info.value.status_code == 400
