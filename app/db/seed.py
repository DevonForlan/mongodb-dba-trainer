"""讀取 curriculum/、questions/ 目錄下的 JSON 來源檔，寫入 database/trainer.db。

可重複執行（以 code / question_code 為 key 做 upsert，不會產生重複資料）。

執行：python -m app.db.seed
"""

import json
from pathlib import Path

from app.db.connection import get_connection

ROOT = Path(__file__).resolve().parent.parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
QUESTIONS_DIR = ROOT / "questions"


def _load_topics() -> list[dict]:
    """讀取 curriculum/topics.json（M10 起為 Domain → Topic 巢狀結構），
    攤平成 seed_topics() 需要的欄位（code/name/category/exam_weight/description/order_index）。

    巢狀結構裡的 certification 相關欄位（domain_id/objective_ids/certification_relevance/legacy）
    只給 app/services/curriculum.py 的驗證與 coverage 計算使用，不寫進 SQLite（見
    docs/curriculum-migration-plan.md 第 13 節：不需要 SQL 查詢的 metadata 留在 JSON 就好）。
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
            raise ValueError(f"未知的 topic_code：{q['topic_code']}（question_id={q['question_id']}）")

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
    print("題庫與主題資料匯入完成。")
