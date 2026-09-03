"""M13 AI Tutor API。

只做三件事：開始/resume 對話、送一則訊息、讀對話歷史。所有 grounding（正確答案、
objective、source_refs、verification_status……）都由 `app/services/ai_tutor.py`
從後端資料重新查詢，這裡完全不接受、也不使用前端傳來的任何題目內容欄位。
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
    """Mock Exam 進行中（尚未交卷）一律禁止 AI Tutor，避免透過 Tutor 洩題。
    交卷之後（finished_at 不為 NULL）才開放。非 mock_exam 模式不受這個限制。
    """
    session = conn.execute("SELECT mode, finished_at FROM quiz_sessions WHERE id = ?", (session_id,)).fetchone()
    if session is None:
        raise HTTPException(status_code=404, detail="quiz session 不存在")
    if session["mode"] == "mock_exam" and session["finished_at"] is None:
        raise HTTPException(status_code=403, detail="AI Tutor is available after the mock exam is submitted.")


@router.post("/start")
def start_tutor(req: StartTutorRequest):
    """開始（或 resume）針對某一題的對話。同一個 (session_id, question_id) 永遠是同一個
    conversation——回到同一題會看到先前對話，不同題目一定是不同 conversation。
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
            raise HTTPException(status_code=404, detail="tutor conversation 不存在")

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
        raise HTTPException(status_code=400, detail="訊息內容不能是空的")

    conn = get_connection()
    try:
        conv = conn.execute(
            "SELECT id, quiz_session_id, question_id FROM tutor_conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if conv is None:
            raise HTTPException(status_code=404, detail="tutor conversation 不存在")

        _assert_mock_exam_allows_tutor(conn, conv["quiz_session_id"])

        try:
            reply = ai_tutor.send_message(conn, conversation_id, req.content.strip())
        except ai_tutor.TutorUnavailableError:
            # AI 失敗絕對不能影響 Quiz/Weakness/Mistake Book/Mock Exam/Dashboard——
            # 這裡只是回一個友善訊息，使用者剛剛提交的訊息已經存進 DB，可以直接重試。
            raise HTTPException(
                status_code=503,
                detail="AI Tutor is temporarily unavailable. Your quiz progress is unaffected.",
            )

        return {"conversation_id": conversation_id, "reply": reply}
    finally:
        conn.close()
