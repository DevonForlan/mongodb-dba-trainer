"""Mock Exam：接近正式 MongoDB Associate DBA 考試的完整模擬考流程。

考試期間不能立即看到正解（見 app/routers/quiz.py 的 submit_answer 對
mode == "mock_exam" 的特殊處理）；所有計分與 domain breakdown 都只在交卷
（finish）之後、只根據「這一次 session」的作答計算，不會混進歷史的
weakness_score。抽題、作答、修改答案全部重用 quiz.py 既有的 Quiz Engine，
這裡沒有另外做一套答題邏輯。
"""

import json

from fastapi import APIRouter, HTTPException

from app.config import load_exam_profile
from app.db.connection import get_connection
from app.routers.quiz import StartQuizRequest, apply_answer_outcome, start_quiz
from app.services import question_variation
from app.services.exam_timing import (
    compute_deadline,
    is_timed_out,
    now_utc_naive,
    parse_sqlite_datetime,
    remaining_seconds,
)

router = APIRouter(prefix="/api/mock-exam", tags=["mock-exam"])


def _available_question_count(conn) -> int:
    return conn.execute("SELECT COUNT(*) AS n FROM questions WHERE is_active = 1").fetchone()["n"]


@router.get("/config")
def get_config():
    """考試規格 + 目前題庫實際可以抽出多少題，不把 75 題這種數字寫死在前端。"""
    profile = load_exam_profile()
    conn = get_connection()
    try:
        available = _available_question_count(conn)
    finally:
        conn.close()

    return {
        "exam_name": profile["exam_name"],
        "configured_question_count": profile["question_count"],
        "available_question_count": available,
        "actual_question_count": min(profile["question_count"], available),
        "time_limit_minutes": profile["time_limit_minutes"],
        "language": profile["language"],
    }


@router.post("/start")
def start_mock_exam():
    """開始一場 Mock Exam：抽全部可用題目、不重複、隨機排序，重用 quiz.py 的 start_quiz。"""
    profile = load_exam_profile()
    conn = get_connection()
    try:
        available_ids = [
            row["id"] for row in conn.execute("SELECT id FROM questions WHERE is_active = 1").fetchall()
        ]
    finally:
        conn.close()

    if not available_ids:
        raise HTTPException(status_code=404, detail="目前沒有可用的題目")

    actual_count = min(profile["question_count"], len(available_ids))
    time_limit_seconds = profile["time_limit_minutes"] * 60

    result = start_quiz(
        StartQuizRequest(
            question_ids=available_ids,
            count=actual_count,
            mode="mock_exam",
            domain=profile["exam_name"],
        )
    )

    conn = get_connection()
    try:
        conn.execute(
            "UPDATE quiz_sessions SET time_limit_seconds = ? WHERE id = ?",
            (time_limit_seconds, result["session_id"]),
        )
        conn.commit()
        started_at = conn.execute(
            "SELECT started_at FROM quiz_sessions WHERE id = ?", (result["session_id"],)
        ).fetchone()["started_at"]
    finally:
        conn.close()

    deadline = compute_deadline(parse_sqlite_datetime(started_at), time_limit_seconds)
    result["time_limit_seconds"] = time_limit_seconds
    result["started_at"] = started_at
    result["deadline"] = deadline.isoformat()
    result["remaining_seconds"] = time_limit_seconds
    return result


def _load_session_or_404(conn, session_id: int):
    session = conn.execute(
        """
        SELECT id, mode, started_at, finished_at, time_limit_seconds, total_questions, variation_seed
        FROM quiz_sessions WHERE id = ?
        """,
        (session_id,),
    ).fetchone()
    if session is None:
        raise HTTPException(status_code=404, detail="mock exam session 不存在")
    if session["mode"] != "mock_exam":
        raise HTTPException(status_code=400, detail="這不是一場 mock exam session")
    return session


def _finalize_if_timed_out(conn, session) -> bool:
    """檢查是否已超時；超時的話自動標記 finished_at（時間到就視同自動交卷偵測到了）。"""
    if session["finished_at"] is not None:
        return False
    timed_out = is_timed_out(
        parse_sqlite_datetime(session["started_at"]), session["time_limit_seconds"], now_utc_naive()
    )
    if timed_out:
        conn.execute(
            "UPDATE quiz_sessions SET finished_at = datetime('now') WHERE id = ? AND finished_at IS NULL",
            (session["id"],),
        )
        conn.commit()
    return timed_out


@router.get("/{session_id}/status")
def get_mock_exam_status(session_id: int):
    """提供前端 reload 後重新計算剩餘時間，權威時間一律以 server 端的 started_at 為準。"""
    conn = get_connection()
    try:
        session = _load_session_or_404(conn, session_id)
        timed_out_now = _finalize_if_timed_out(conn, session)
        finished = session["finished_at"] is not None or timed_out_now

        answered_count = conn.execute(
            "SELECT COUNT(*) AS n FROM quiz_session_answers WHERE session_id = ?", (session_id,)
        ).fetchone()["n"]

        started_dt = parse_sqlite_datetime(session["started_at"])
        deadline = compute_deadline(started_dt, session["time_limit_seconds"])
        remaining = 0 if finished else remaining_seconds(started_dt, session["time_limit_seconds"], now_utc_naive())

        return {
            "session_id": session_id,
            "started_at": session["started_at"],
            "deadline": deadline.isoformat(),
            "remaining_seconds": remaining,
            "finished": finished,
            "answered_count": answered_count,
            "total_count": session["total_questions"],
        }
    finally:
        conn.close()


@router.post("/{session_id}/finish")
def finish_mock_exam(session_id: int):
    """交卷：計分、算 domain breakdown。可以提前交卷（允許有未作答題目）；
    再次呼叫（例如使用者重複點交卷）是安全的——不會重複更新錯題本，只是重新回傳同樣的結果。
    """
    conn = get_connection()
    try:
        session = _load_session_or_404(conn, session_id)
        first_finish = session["finished_at"] is None

        answer_rows = conn.execute(
            """
            SELECT qsa.question_id, qsa.is_correct, t.category AS domain, t.name AS topic
            FROM quiz_session_answers qsa
            JOIN questions q ON q.id = qsa.question_id
            JOIN topics t ON t.id = q.topic_id
            WHERE qsa.session_id = ?
            """,
            (session_id,),
        ).fetchall()

        if first_finish:
            for row in answer_rows:
                apply_answer_outcome(conn, row["question_id"], bool(row["is_correct"]))

        total_questions = session["total_questions"]
        answered = len(answer_rows)
        unanswered = total_questions - answered
        correct = sum(row["is_correct"] for row in answer_rows)
        incorrect = answered - correct
        percentage = round(100.0 * correct / total_questions, 1) if total_questions else 0.0

        started_dt = parse_sqlite_datetime(session["started_at"])
        finished_at_value = session["finished_at"]
        if finished_at_value is None:
            finished_at_value = now_utc_naive().strftime("%Y-%m-%d %H:%M:%S")
        finished_dt = parse_sqlite_datetime(finished_at_value)
        duration_seconds = max(0, int((finished_dt - started_dt).total_seconds()))

        breakdown_by_domain: dict[str, dict] = {}
        for row in answer_rows:
            entry = breakdown_by_domain.setdefault(
                row["domain"], {"domain": row["domain"], "correct": 0, "total": 0}
            )
            entry["total"] += 1
            entry["correct"] += row["is_correct"]
        domain_breakdown = [
            {
                "domain": entry["domain"],
                "correct": entry["correct"],
                "total": entry["total"],
                "percentage": round(100.0 * entry["correct"] / entry["total"], 1) if entry["total"] else 0.0,
            }
            for entry in breakdown_by_domain.values()
        ]
        domain_breakdown.sort(key=lambda d: d["domain"])

        if first_finish:
            conn.execute(
                """
                UPDATE quiz_sessions
                SET finished_at = ?, correct_count = ?, score_percent = ?
                WHERE id = ?
                """,
                (finished_at_value, correct, percentage, session_id),
            )
            conn.commit()

        return {
            "session_id": session_id,
            "total_questions": total_questions,
            "answered": answered,
            "unanswered": unanswered,
            "correct": correct,
            "incorrect": incorrect,
            "percentage": percentage,
            "duration_seconds": duration_seconds,
            "domain_breakdown": domain_breakdown,
        }
    finally:
        conn.close()


@router.get("/{session_id}/review")
def get_mock_exam_review(session_id: int):
    """交卷後才能看的逐題詳解：User Answer / Correct Answer / Correct-Incorrect / 解析。"""
    conn = get_connection()
    try:
        session = _load_session_or_404(conn, session_id)
        if session["finished_at"] is None and not _finalize_if_timed_out(conn, session):
            raise HTTPException(status_code=409, detail="考試尚未交卷，不能查看詳解")

        rows = conn.execute(
            """
            SELECT
                q.id AS question_id, q.question_code, q.question_text, q.options_json,
                q.correct_answer_json, q.explanation, q.wrong_answer_explanations_json,
                t.category AS domain, t.name AS topic,
                qsa.selected_answer_json, qsa.is_correct
            FROM quiz_session_answers qsa
            JOIN questions q ON q.id = qsa.question_id
            JOIN topics t ON t.id = q.topic_id
            WHERE qsa.session_id = ?
            ORDER BY qsa.id
            """,
            (session_id,),
        ).fetchall()

        # 重現使用者交卷當下實際看到的呈現（wording variant / option 順序），而不是
        # 直接顯示 DB 的 canonical 內容——同一個 session 的 variation_seed 永遠算出
        # 同一個結果，所以這裡不需要另外存一份 presentation，直接重算就完全一致。
        variants = question_variation.load_variants()
        items = []
        for row in rows:
            presentation = question_variation.build_presentation(
                question_code=row["question_code"],
                question_text=row["question_text"],
                options=json.loads(row["options_json"]),
                correct_answer=json.loads(row["correct_answer_json"]),
                wrong_answer_explanations=json.loads(row["wrong_answer_explanations_json"] or "{}"),
                variation_seed=session["variation_seed"],
                variants=variants,
            )
            items.append(
                {
                    "question_id": row["question_id"],
                    "question_code": row["question_code"],
                    "domain": row["domain"],
                    "topic": row["topic"],
                    "question_text": presentation["question_text"],
                    "options": presentation["options"],
                    "user_answer": json.loads(row["selected_answer_json"]),
                    "correct_answer": presentation["correct_answer"],
                    "is_correct": bool(row["is_correct"]),
                    "explanation": row["explanation"],
                    "wrong_answer_explanations": presentation["wrong_answer_explanations"],
                }
            )
        return {"session_id": session_id, "items": items}
    finally:
        conn.close()


def build_mock_history(conn) -> list[dict]:
    """已交卷的 Mock Exam 歷史紀錄（最新在前）。接受呼叫端已開好的 connection，
    讓 M15 readiness engine 可以跟其他查詢共用同一個 conn，不必另外開一條連線。
    """
    rows = conn.execute(
        """
        SELECT id AS session_id, started_at, finished_at, total_questions, score_percent
        FROM quiz_sessions
        WHERE mode = 'mock_exam' AND finished_at IS NOT NULL
        ORDER BY finished_at DESC
        """
    ).fetchall()
    history = []
    for row in rows:
        started_dt = parse_sqlite_datetime(row["started_at"])
        finished_dt = parse_sqlite_datetime(row["finished_at"])
        history.append(
            {
                "session_id": row["session_id"],
                "date": row["finished_at"][:10],
                "score": row["score_percent"],
                "question_count": row["total_questions"],
                "duration_seconds": max(0, int((finished_dt - started_dt).total_seconds())),
            }
        )
    return history


@router.get("/history")
def get_mock_exam_history():
    """已交卷的 Mock Exam 歷史紀錄，V1 不做趨勢圖，只回傳清單。"""
    conn = get_connection()
    try:
        return build_mock_history(conn)
    finally:
        conn.close()
