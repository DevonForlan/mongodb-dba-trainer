"""Quiz practice mode: start a session, submit answers question by question, finish the session and score it."""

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
    """Start a practice session. Pick exactly one of four ways to select questions:

    - `domain`: draw from a single domain (the original M3 behavior)
    - `topic_ids`: draw from a mix of specified topics (reused by the Weakness
      page's Review Weak Areas)
    - `question_ids`: draw from an exact list of question ids (reused by Daily
      Review to pull today's due mistakes)
    - `random=True`: V1.1 Random Practice — no domain filter, draw randomly
      from the entire Certification Question Bank (across all domains).
      Deliberately reuses the exact same quiz session / answer / mistake_book /
      weakness / readiness pipeline as the other modes — the only difference
      is how questions are selected; everything downstream of selection
      (variation/shuffle, stats) shares the same code path as by-domain
      practice rather than being a separate quiz engine.
    """
    conn = get_connection()
    try:
        # M14: the extra JOIN on topics is only to bring along the existing
        # domain/topic/difficulty columns for the frontend's question metadata
        # display — it's not adding any new stats logic.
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
                raise HTTPException(status_code=404, detail="No questions match the given criteria")
            topic_id_for_session = None
            domain_label = req.domain or "Daily Review"
        elif req.random:
            # No topic/domain filter — draw randomly from the whole current
            # Certification Question Bank. ORDER BY RANDOM() LIMIT ? already
            # guarantees each question id appears at most once in a single
            # query (there's no source of duplicate rows), and naturally
            # caps "requested count > available questions" at whatever is
            # actually available, so no extra count check is needed.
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
                raise HTTPException(status_code=404, detail="No questions are currently available in the question bank")
            topic_id_for_session = None
            domain_label = "Random Practice"
        else:
            if req.topic_ids:
                placeholders = ",".join("?" * len(req.topic_ids))
                topic_rows = conn.execute(
                    f"SELECT id FROM topics WHERE id IN ({placeholders})", req.topic_ids
                ).fetchall()
                if not topic_rows:
                    raise HTTPException(status_code=404, detail="No matching topic_ids found")
                topic_ids = [row["id"] for row in topic_rows]
                domain_label = req.domain or "Weak Areas Review"
            elif req.domain:
                topic_rows = conn.execute(
                    "SELECT id FROM topics WHERE category = ?", (req.domain,)
                ).fetchall()
                if not topic_rows:
                    raise HTTPException(status_code=404, detail=f"Domain not found: {req.domain}")
                topic_ids = [row["id"] for row in topic_rows]
                domain_label = req.domain
            else:
                raise HTTPException(status_code=400, detail="One of domain, topic_ids, question_ids, or random must be provided")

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
                raise HTTPException(status_code=404, detail="No questions match the given criteria")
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
    """Update the mistake book and review schedule after a right/wrong answer
    (existing M4/M6 logic, pulled into a function so it can be reused).

    practice / weak_review / daily_review call this immediately on every
    answer submission. mock_exam is different — since answers can be changed
    back and forth during the exam, this is only called once, at submit time,
    against the "final answer" (see app/routers/mock_exam.py), so that
    changing an answer mid-exam doesn't get the mistake book / review
    schedule double-counted.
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

    # If this question was previously answered wrong (already has a
    # mistake_book row), a correct answer now should advance the review schedule.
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
    # Only the streak can push mastered from 0 to 1; a question already
    # manually marked mastered won't get flipped back to 0 here just because
    # the streak hasn't hit the threshold (that only happens on the wrong-answer path).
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
    """Submit (or change) the answer to one question.

    Submitting again for the same question in the same session overwrites the
    previous answer (`quiz_session_answers` has a unique index on
    `(session_id, question_id)`) — this is what Mock Exam needs to let users
    go back and forth between questions and change answers. It has no
    behavioral effect on practice / weak_review / daily_review, since those
    modes' existing UI never re-answers a question, so this UPDATE branch
    never fires for them.

    Behavior differs when `mode == "mock_exam"`:
    - Answering is rejected once the exam has been submitted or has timed out
      (timeout is enforced server-side, not just trusted from the frontend timer)
    - The response omits the correct answer/explanation to avoid leaking
      answers mid-exam; the response shape for other modes is unchanged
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
            raise HTTPException(status_code=404, detail="Quiz session not found")

        is_mock_exam = session["mode"] == "mock_exam"
        if is_mock_exam:
            if session["finished_at"] is not None:
                raise HTTPException(status_code=409, detail="The exam has already ended; answers can no longer be submitted")
            if session["time_limit_seconds"] is not None and is_timed_out(
                parse_sqlite_datetime(session["started_at"]), session["time_limit_seconds"], now_utc_naive()
            ):
                conn.execute(
                    "UPDATE quiz_sessions SET finished_at = datetime('now') WHERE id = ? AND finished_at IS NULL",
                    (session_id,),
                )
                conn.commit()
                raise HTTPException(status_code=409, detail="Time's up — the exam has been ended automatically")

        question = conn.execute(
            """
            SELECT question_code, question_text, options_json, correct_answer_json,
                   explanation, wrong_answer_explanations_json, keywords_json
            FROM questions WHERE id = ?
            """,
            (req.question_id,),
        ).fetchone()
        if question is None:
            raise HTTPException(status_code=404, detail="Question not found")

        # Recompute "what was presented to the user" using this session's
        # variation_seed — both correctness checking and
        # wrong_answer_explanations need to line up with the option order the
        # user actually saw, not the raw canonical DB order. When
        # variation_seed is NULL (a pre-M12 legacy session), build_presentation
        # falls back to canonical order, matching pre-M12 behavior.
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
            # Don't reveal the correct answer before submission; the mistake
            # book/review schedule update is deferred to submit time, applied
            # once against the "final answer".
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
            raise HTTPException(status_code=404, detail="Quiz session not found")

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
