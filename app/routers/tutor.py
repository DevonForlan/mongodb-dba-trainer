"""M13 AI Tutor API.

Only does three things: start/resume a conversation, send a message, read
conversation history. All grounding (correct answer, objective, source_refs,
verification_status, ...) is re-fetched from backend data by
`app/services/ai_tutor.py` — this router never accepts or uses any
question-content fields sent from the frontend.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.connection import get_connection
from app.services import ai_tutor

router = APIRouter(prefix="/api/tutor", tags=["tutor"])


class StartTutorRequest(BaseModel):
    session_id: int
    question_id: int


class TutorMessageRequest(BaseModel):
    content: str


def _assert_mock_exam_allows_tutor(conn, session_id: int) -> None:
    """AI Tutor is always blocked while a Mock Exam is in progress (not yet
    submitted), to prevent leaking answers through the Tutor. It's only
    allowed after submission (finished_at is not NULL). Non-mock_exam modes
    aren't subject to this restriction.
    """
    session = conn.execute("SELECT mode, finished_at FROM quiz_sessions WHERE id = ?", (session_id,)).fetchone()
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz session not found")
    if session["mode"] == "mock_exam" and session["finished_at"] is None:
        raise HTTPException(status_code=403, detail="AI Tutor is available after the mock exam is submitted.")


@router.post("/start")
def start_tutor(req: StartTutorRequest):
    """Start (or resume) the conversation for a given question. The same
    (session_id, question_id) always maps to the same conversation — going
    back to the same question shows the prior conversation, and a different
    question is always a different conversation.
    """
    conn = get_connection()
    try:
        _assert_mock_exam_allows_tutor(conn, req.session_id)

        try:
            context = ai_tutor.build_tutor_context(conn, req.session_id, req.question_id)
        except ValueError as e:
            raise HTTPException(status_code=409, detail=str(e))

        conversation_id = ai_tutor.get_or_create_conversation(conn, req.session_id, req.question_id)
        messages = ai_tutor.load_messages(conn, conversation_id)

        return {
            "conversation_id": conversation_id,
            "question_id": req.question_id,
            "presented_question": context.presented_question,
            "presented_options": context.presented_options,
            "user_is_correct": context.user_is_correct,
            "source_refs": context.source_refs,
            "verification_status": context.verification_status,
            "messages": messages,
        }
    finally:
        conn.close()


@router.get("/{conversation_id}")
def get_tutor_conversation(conversation_id: int):
    conn = get_connection()
    try:
        conv = conn.execute(
            "SELECT id, quiz_session_id, question_id FROM tutor_conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if conv is None:
            raise HTTPException(status_code=404, detail="Tutor conversation not found")

        _assert_mock_exam_allows_tutor(conn, conv["quiz_session_id"])

        messages = ai_tutor.load_messages(conn, conversation_id)
        return {
            "conversation_id": conversation_id,
            "session_id": conv["quiz_session_id"],
            "question_id": conv["question_id"],
            "messages": messages,
        }
    finally:
        conn.close()


@router.post("/{conversation_id}/message")
def post_tutor_message(conversation_id: int, req: TutorMessageRequest):
    if not req.content or not req.content.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty")

    conn = get_connection()
    try:
        conv = conn.execute(
            "SELECT id, quiz_session_id, question_id FROM tutor_conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if conv is None:
            raise HTTPException(status_code=404, detail="Tutor conversation not found")

        _assert_mock_exam_allows_tutor(conn, conv["quiz_session_id"])

        try:
            reply = ai_tutor.send_message(conn, conversation_id, req.content.strip())
        except ai_tutor.TutorUnavailableError:
            # An AI failure must never affect Quiz/Weakness/Mistake
            # Book/Mock Exam/Dashboard — this just returns a friendly
            # message; the user's just-submitted message is already saved to
            # the DB, so they can simply retry.
            raise HTTPException(
                status_code=503,
                detail="AI Tutor is temporarily unavailable. Your quiz progress is unaffected.",
            )

        return {"conversation_id": conversation_id, "reply": reply}
    finally:
        conn.close()
