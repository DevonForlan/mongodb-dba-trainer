"""Quiz 練習模式：開始場次、逐題提交作答、結束場次計分。"""

import json
import secrets
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.connection import get_connection
from app.services import curriculum, question_variation
from app.services.exam_timing import is_timed_out, now_utc_naive, parse_sqlite_datetime
from app.services.review_schedule import compute_next_review, is_mastered

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


class StartQuizRequest(BaseModel):
    domain: str | None = None
    topic_ids: list[int] | None = None
    question_ids: list[int] | None = None
    random: bool = False
    count: int = 10
    mode: str = "practice"


class AnswerRequest(BaseModel):
    question_id: int
    selected: list[int]


@router.post("/start")
def start_quiz(req: StartQuizRequest):
    """開始一場練習。三種抽題方式擇一：

    - `domain`：單一 domain 抽題（原本 M3 的用法）
    - `topic_ids`：指定多個 topic 混抽（供 Weakness 頁面的 Review Weak Areas 重用）
    - `question_ids`：指定確切的題目清單（供 Daily Review 重用，抽今天到期的錯題）
    - `random=True`：V1.1 Random Practice，不挑 domain，直接從整個 Certification
      Question Bank（跨所有 domain）隨機抽題。刻意重用跟其他模式完全相同的
      quiz session / answer / mistake_book / weakness / readiness 流程——差別
      只在「怎麼選題」這一步，選出題目之後的路徑（variation/shuffle、統計）
      跟 by-domain practice 完全共用同一段程式碼，不是另一套 quiz engine。
    """
    conn = get_connection()
    try:
        # M14：多 JOIN 一次 topics 只是為了把 domain/topic/difficulty 這幾個既有欄位
        # 一起帶出來給前端顯示題目 metadata，不是新增統計邏輯。
        question_columns = (
            "q.id AS id, q.question_code AS question_code, q.question_type AS question_type, "
            "q.question_text AS question_text, q.options_json AS options_json, "
            "q.correct_answer_json AS correct_answer_json, "
            "q.wrong_answer_explanations_json AS wrong_answer_explanations_json, "
            "q.difficulty AS difficulty, t.category AS topic_domain, t.name AS topic_name"
        )
        if req.question_ids:
            placeholders = ",".join("?" * len(req.question_ids))
            question_rows = conn.execute(
                f"""
                SELECT {question_columns}
                FROM questions q
                JOIN topics t ON t.id = q.topic_id
                WHERE q.is_active = 1 AND q.id IN ({placeholders})
                ORDER BY RANDOM()
                LIMIT ?
                """,
                (*req.question_ids, req.count),
            ).fetchall()
            if not question_rows:
                raise HTTPException(status_code=404, detail="目前沒有符合條件的題目")
            topic_id_for_session = None
            domain_label = req.domain or "Daily Review"
        elif req.random:
            # 不限定 topic/domain，直接從整個現行 Certification Question Bank
            # 隨機抽題。ORDER BY RANDOM() LIMIT ? 本身就保證同一次查詢裡每個
            # question id 只出現一次（沒有重複列的來源），也自然把
            # 「request 數量 > 可用題數」限制在實際可用的題數以內，不需要另外
            # 補一層數量檢查。
            question_rows = conn.execute(
                f"""
                SELECT {question_columns}
                FROM questions q
                JOIN topics t ON t.id = q.topic_id
                WHERE q.is_active = 1
                ORDER BY RANDOM()
                LIMIT ?
                """,
                (req.count,),
            ).fetchall()
            if not question_rows:
                raise HTTPException(status_code=404, detail="目前題庫沒有可用的題目")
            topic_id_for_session = None
            domain_label = "Random Practice"
        else:
            if req.topic_ids:
                placeholders = ",".join("?" * len(req.topic_ids))
                topic_rows = conn.execute(
                    f"SELECT id FROM topics WHERE id IN ({placeholders})", req.topic_ids
                ).fetchall()
                if not topic_rows:
                    raise HTTPException(status_code=404, detail="找不到指定的 topic_ids")
                topic_ids = [row["id"] for row in topic_rows]
                domain_label = req.domain or "Weak Areas Review"
            elif req.domain:
                topic_rows = conn.execute(
                    "SELECT id FROM topics WHERE category = ?", (req.domain,)
                ).fetchall()
                if not topic_rows:
                    raise HTTPException(status_code=404, detail=f"找不到 domain：{req.domain}")
                topic_ids = [row["id"] for row in topic_rows]
                domain_label = req.domain
            else:
                raise HTTPException(status_code=400, detail="必須提供 domain、topic_ids、question_ids 或 random 其中之一")

            placeholders = ",".join("?" * len(topic_ids))
            question_rows = conn.execute(
                f"""
                SELECT {question_columns}
                FROM questions q
                JOIN topics t ON t.id = q.topic_id
                WHERE q.is_active = 1 AND q.topic_id IN ({placeholders})
                ORDER BY RANDOM()
                LIMIT ?
                """,
                (*topic_ids, req.count),
            ).fetchall()
            if not question_rows:
                raise HTTPException(status_code=404, detail="目前沒有符合條件的題目")
            topic_id_for_session = topic_ids[0] if len(topic_ids) == 1 else None

        variation_seed = secrets.randbelow(2**31)
        cursor = conn.execute(
            "INSERT INTO quiz_sessions (mode, topic_id, total_questions, variation_seed) VALUES (?, ?, ?, ?)",
            (req.mode, topic_id_for_session, len(question_rows), variation_seed),
        )
        session_id = cursor.lastrowid
        conn.commit()

        is_daily_review = req.mode == "daily_review"
        variants = question_variation.load_variants()
        all_questions_by_code = curriculum.load_all_questions()
        questions = []
        for row in question_rows:
            avoid_index = None
            if is_daily_review:
                mistake_row = conn.execute(
                    "SELECT last_variant_index FROM mistake_book WHERE question_id = ?", (row["id"],)
                ).fetchone()
                if mistake_row is not None:
                    avoid_index = mistake_row["last_variant_index"]

            presentation = question_variation.build_presentation(
                question_code=row["question_code"],
                question_text=row["question_text"],
                options=json.loads(row["options_json"]),
                correct_answer=json.loads(row["correct_answer_json"]),
                wrong_answer_explanations=json.loads(row["wrong_answer_explanations_json"] or "{}"),
                variation_seed=variation_seed,
                variants=variants,
                avoid_question_variant_index=avoid_index,
            )

            if is_daily_review:
                conn.execute(
                    "UPDATE mistake_book SET last_variant_index = ? WHERE question_id = ?",
                    (presentation["question_variant_index"], row["id"]),
                )

            base_question = all_questions_by_code.get(row["question_code"], {})
            questions.append(
                {
                    "question_id": row["id"],
                    "question_code": row["question_code"],
                    "question_type": row["question_type"],
                    "question_text": presentation["question_text"],
                    "options": presentation["options"],
                    "domain": row["topic_domain"],
                    "topic": row["topic_name"],
                    "difficulty": row["difficulty"],
                    "objective_id": base_question.get("objective_id"),
                }
            )
        if is_daily_review:
            conn.commit()
        return {"session_id": session_id, "domain": domain_label, "questions": questions}
    finally:
        conn.close()


def apply_answer_outcome(conn, question_id: int, is_correct: bool) -> None:
    """答對/答錯後更新錯題本與複習排程（M4/M6 的既有邏輯，抽成函式方便重用）。

    practice / weak_review / daily_review 在每次作答當下呼叫。mock_exam 因為作答期間
    可以來回修改答案，改成交卷時只對「最終答案」呼叫一次（見 app/routers/mock_exam.py），
    避免考試中途反覆修改答案讓錯題本/複習排程被重複計算。
    """
    if not is_correct:
        conn.execute(
            """
            INSERT INTO mistake_book (question_id, wrong_count, first_wrong_at, last_wrong_at, next_review_due, consecutive_correct)
            VALUES (?, 1, datetime('now'), datetime('now'), date('now', '+1 day'), 0)
            ON CONFLICT(question_id) DO UPDATE SET
                wrong_count = wrong_count + 1,
                last_wrong_at = datetime('now'),
                mastered = 0,
                next_review_due = date('now', '+1 day'),
                consecutive_correct = 0
            """,
            (question_id,),
        )
        return

    # 這一題曾經答錯過（mistake_book 已有一筆）的話，答對要往前推進複習排程。
    mistake_row = conn.execute(
        "SELECT consecutive_correct, mastered FROM mistake_book WHERE question_id = ?",
        (question_id,),
    ).fetchone()
    if mistake_row is None:
        return

    next_due, new_streak = compute_next_review(
        today=date.today(),
        previous_consecutive_correct=mistake_row["consecutive_correct"],
        is_correct=True,
    )
    # 只由 streak 把 mastered 從 0 推到 1；已經手動標記 mastered 的題目，
    # 不會因為 streak 還沒到門檻就被這裡改回 0（那是答錯路徑才會做的事）。
    new_mastered = bool(mistake_row["mastered"]) or is_mastered(new_streak)
    conn.execute(
        """
        UPDATE mistake_book
        SET consecutive_correct = ?,
            next_review_due = ?,
            last_reviewed_at = datetime('now'),
            mastered = ?
        WHERE question_id = ?
        """,
        (new_streak, next_due.isoformat(), int(new_mastered), question_id),
    )


@router.post("/{session_id}/answer")
def submit_answer(session_id: int, req: AnswerRequest):
    """提交（或修改）一題的答案。

    同一個 session 對同一題再次提交會覆蓋前一次的答案（`quiz_session_answers` 對
    `(session_id, question_id)` 有唯一索引），這是 Mock Exam「上一題/下一題來回修改
    答案」需要的能力；對 practice / weak_review / daily_review 沒有行為影響，這幾種
    模式的既有 UI 本來就不會回頭改答案，也就不會觸發這個 UPDATE 分支。

    `mode == "mock_exam"` 時行為不同：
    - 考試已交卷或已超時就拒絕再作答（伺服器端強制驗證超時，不是只信前端計時器）
    - 回應內容不含正解/解析，避免考試中洩題；其餘模式的回應格式維持原樣不變
    """
    conn = get_connection()
    try:
        session = conn.execute(
            """
            SELECT id, mode, started_at, finished_at, time_limit_seconds, variation_seed
            FROM quiz_sessions WHERE id = ?
            """,
            (session_id,),
        ).fetchone()
        if session is None:
            raise HTTPException(status_code=404, detail="quiz session 不存在")

        is_mock_exam = session["mode"] == "mock_exam"
        if is_mock_exam:
            if session["finished_at"] is not None:
                raise HTTPException(status_code=409, detail="考試已結束，無法再作答")
            if session["time_limit_seconds"] is not None and is_timed_out(
                parse_sqlite_datetime(session["started_at"]), session["time_limit_seconds"], now_utc_naive()
            ):
                conn.execute(
                    "UPDATE quiz_sessions SET finished_at = datetime('now') WHERE id = ? AND finished_at IS NULL",
                    (session_id,),
                )
                conn.commit()
                raise HTTPException(status_code=409, detail="考試時間已到，已自動結束")

        question = conn.execute(
            """
            SELECT question_code, question_text, options_json, correct_answer_json,
                   explanation, wrong_answer_explanations_json, keywords_json
            FROM questions WHERE id = ?
            """,
            (req.question_id,),
        ).fetchone()
        if question is None:
            raise HTTPException(status_code=404, detail="題目不存在")

        # 用這個 session 的 variation_seed 重新算出「當初呈現給使用者的樣子」，
        # 正確性判斷跟 wrong_answer_explanations 都要對齊使用者實際看到的選項順序，
        # 不能直接拿 DB 原始（canonical）順序比對。variation_seed 是 NULL（M12 之前的
        # 舊 session）時，build_presentation 會 fallback 成 canonical 順序，行為等同
        # M12 之前。
        presentation = question_variation.build_presentation(
            question_code=question["question_code"],
            question_text=question["question_text"],
            options=json.loads(question["options_json"]),
            correct_answer=json.loads(question["correct_answer_json"]),
            wrong_answer_explanations=json.loads(question["wrong_answer_explanations_json"] or "{}"),
            variation_seed=session["variation_seed"],
        )
        correct_answer = presentation["correct_answer"]
        is_correct = sorted(req.selected) == sorted(correct_answer)

        conn.execute(
            """
            INSERT INTO quiz_session_answers (session_id, question_id, selected_answer_json, is_correct, answered_at)
            VALUES (?, ?, ?, ?, datetime('now'))
            ON CONFLICT(session_id, question_id) DO UPDATE SET
                selected_answer_json = excluded.selected_answer_json,
                is_correct = excluded.is_correct,
                answered_at = excluded.answered_at
            """,
            (session_id, req.question_id, json.dumps(req.selected), int(is_correct)),
        )

        if is_mock_exam:
            # 交卷前不揭露正解；錯題本/複習排程的更新留到交卷時對「最終答案」做一次。
            answered_count = conn.execute(
                "SELECT COUNT(*) AS n FROM quiz_session_answers WHERE session_id = ?", (session_id,)
            ).fetchone()["n"]
            total_count = conn.execute(
                "SELECT total_questions FROM quiz_sessions WHERE id = ?", (session_id,)
            ).fetchone()["total_questions"]
            conn.commit()
            return {
                "accepted": True,
                "question_id": req.question_id,
                "answered": True,
                "answered_count": answered_count,
                "total_count": total_count,
            }

        apply_answer_outcome(conn, req.question_id, is_correct)
        conn.commit()

        return {
            "is_correct": is_correct,
            "correct_answer": correct_answer,
            "explanation": question["explanation"],
            "wrong_answer_explanations": presentation["wrong_answer_explanations"],
            "keywords": json.loads(question["keywords_json"] or "[]"),
        }
    finally:
        conn.close()


@router.post("/{session_id}/finish")
def finish_quiz(session_id: int):
    conn = get_connection()
    try:
        session = conn.execute(
            "SELECT id FROM quiz_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if session is None:
            raise HTTPException(status_code=404, detail="quiz session 不存在")

        stats = conn.execute(
            """
            SELECT COUNT(*) AS total_answered, COALESCE(SUM(is_correct), 0) AS correct_count
            FROM quiz_session_answers WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()
        total_answered = stats["total_answered"]
        correct_count = stats["correct_count"]
        score_percent = round(100.0 * correct_count / total_answered, 1) if total_answered else 0.0

        conn.execute(
            """
            UPDATE quiz_sessions
            SET finished_at = datetime('now'), total_questions = ?, correct_count = ?, score_percent = ?
            WHERE id = ?
            """,
            (total_answered, correct_count, score_percent, session_id),
        )
        conn.commit()

        return {
            "session_id": session_id,
            "total_questions": total_answered,
            "correct_count": correct_count,
            "score_percent": score_percent,
        }
    finally:
        conn.close()
