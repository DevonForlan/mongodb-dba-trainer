"""M14: /api/mistakes adds consecutive_correct + status fields (reusing the
existing classify_mistake_status(), not a new algorithm), for the mistake book
page to display Streak / Status badges.
"""

from app.routers.mistakes import list_mistakes
from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer
from app.services.review_schedule import classify_mistake_status


def test_list_mistakes_includes_status_and_streak(temp_db):
    r = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q = r["questions"][0]
    submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=[999]))  # deliberately wrong answer

    rows = list_mistakes()
    assert len(rows) == 1
    row = rows[0]
    assert row["question_id"] == q["question_id"]
    assert "consecutive_correct" in row
    assert row["status"] == classify_mistake_status(bool(row["mastered"]), row["consecutive_correct"])


def test_empty_mistake_book_returns_empty_list(temp_db):
    assert list_mistakes() == []
