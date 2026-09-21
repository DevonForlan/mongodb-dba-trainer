"""Reads the JSON source files under curriculum/ and questions/ and writes them into
database/trainer.db.

Safe to run more than once (upserts keyed on code / question_code, so it won't create
duplicates).

Run: python -m app.db.seed
"""

import json
from pathlib import Path

from app.db.connection import get_connection

ROOT = Path(__file__).resolve().parent.parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
QUESTIONS_DIR = ROOT / "questions"


def _load_topics() -> list[dict]:
    """Reads curriculum/topics.json (a nested Domain -> Topic structure since M10) and
    flattens it into the fields seed_topics() needs (code/name/category/exam_weight/
    description/order_index).

    The certification-related fields in the nested structure (domain_id/objective_ids/
    certification_relevance/legacy) are only used by app/services/curriculum.py for
    validation and coverage calculations, and are not written into SQLite (see
    docs/curriculum-migration-plan.md section 13: metadata that doesn't need to be
    SQL-queryable can just stay in JSON).
    """
    path = CURRICULUM_DIR / "topics.json"
    domains = json.loads(path.read_text(encoding="utf-8"))
    flattened = []
    for domain in domains:
        category = domain["category"]
        for topic in domain["topics"]:
            flattened.append(
                {
                    "code": topic["topic_id"],
                    "name": topic["topic"],
                    "category": category,
                    "exam_weight": topic.get("exam_weight"),
                    "description": topic.get("description"),
                    "order_index": topic["order_index"],
                }
            )
    return flattened


def _load_questions() -> list[dict]:
    questions = []
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        questions.extend(json.loads(path.read_text(encoding="utf-8")))
    return questions


def seed_topics(conn) -> dict[str, int]:
    code_to_id: dict[str, int] = {}
    for t in _load_topics():
        conn.execute(
            """
            INSERT INTO topics (code, name, category, exam_weight, description, order_index)
            VALUES (:code, :name, :category, :exam_weight, :description, :order_index)
            ON CONFLICT(code) DO UPDATE SET
                name = excluded.name,
                category = excluded.category,
                exam_weight = excluded.exam_weight,
                description = excluded.description,
                order_index = excluded.order_index
            """,
            t,
        )
    conn.commit()
    for row in conn.execute("SELECT id, code FROM topics"):
        code_to_id[row["code"]] = row["id"]
    return code_to_id


def seed_questions(conn, code_to_topic_id: dict[str, int]) -> None:
    for q in _load_questions():
        topic_id = code_to_topic_id.get(q["topic_code"])
        if topic_id is None:
            raise ValueError(f"Unknown topic_code: {q['topic_code']} (question_id={q['question_id']})")

        conn.execute(
            """
            INSERT INTO questions (
                question_code, topic_id, question_text, question_type,
                options_json, correct_answer_json, explanation,
                wrong_answer_explanations_json, keywords_json,
                difficulty, source
            ) VALUES (
                :question_code, :topic_id, :question_text, :question_type,
                :options_json, :correct_answer_json, :explanation,
                :wrong_answer_explanations_json, :keywords_json,
                :difficulty, :source
            )
            ON CONFLICT(question_code) DO UPDATE SET
                topic_id = excluded.topic_id,
                question_text = excluded.question_text,
                question_type = excluded.question_type,
                options_json = excluded.options_json,
                correct_answer_json = excluded.correct_answer_json,
                explanation = excluded.explanation,
                wrong_answer_explanations_json = excluded.wrong_answer_explanations_json,
                keywords_json = excluded.keywords_json,
                difficulty = excluded.difficulty,
                source = excluded.source,
                updated_at = datetime('now')
            """,
            {
                "question_code": q["question_id"],
                "topic_id": topic_id,
                "question_text": q["question"],
                "question_type": q["question_type"],
                "options_json": json.dumps(q["options"], ensure_ascii=False),
                "correct_answer_json": json.dumps(q["correct_answer"], ensure_ascii=False),
                "explanation": q.get("explanation"),
                "wrong_answer_explanations_json": json.dumps(
                    q.get("wrong_answer_explanations", {}), ensure_ascii=False
                ),
                "keywords_json": json.dumps(q.get("keywords", []), ensure_ascii=False),
                "difficulty": q.get("difficulty", "medium"),
                "source": q.get("source"),
            },
        )
    conn.commit()


def seed() -> None:
    conn = get_connection()
    try:
        code_to_topic_id = seed_topics(conn)
        seed_questions(conn, code_to_topic_id)
    finally:
        conn.close()


if __name__ == "__main__":
    seed()
    print("Question bank and topic data imported.")
