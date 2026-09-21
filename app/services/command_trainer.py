"""M16A Command Trainer: scenario-based MongoDB command practice ("given this
scenario, what command should I run" / "given this command output, what does
it mean"), deliberately kept fully separate from the Certification Question
Bank — scenario data lives in `command_trainer/*.json` (not `questions/`),
attempts are written to `command_trainer_attempts` (not
`quiz_sessions`/`mistake_book`), and none of it is read by the
weakness/dashboard stats logic.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.db.connection import get_connection

ROOT = Path(__file__).resolve().parent.parent.parent
COMMAND_TRAINER_DIR = ROOT / "command_trainer"


def load_scenarios() -> list[dict]:
    scenarios: list[dict] = []
    for path in sorted(COMMAND_TRAINER_DIR.glob("*.json")):
        scenarios.extend(json.loads(path.read_text(encoding="utf-8")))
    return scenarios


def get_scenario(scenario_id: str) -> dict | None:
    return next((s for s in load_scenarios() if s["scenario_id"] == scenario_id), None)


def list_categories() -> list[str]:
    categories: list[str] = []
    for s in load_scenarios():
        if s["category"] not in categories:
            categories.append(s["category"])
    return categories


def list_scenarios(category: str | None = None) -> list[dict]:
    """Return the trimmed-down fields for the frontend list view (no correct_answer/explanation, to avoid spoiling the answer before it's attempted)."""
    scenarios = load_scenarios()
    if category:
        scenarios = [s for s in scenarios if s["category"] == category]
    return [
        {
            "scenario_id": s["scenario_id"],
            "category": s["category"],
            "command_type": s["command_type"],
            "difficulty": s["difficulty"],
            "scenario": s["scenario"],
            "prompt": s["prompt"],
            "options": s["options"],
        }
        for s in scenarios
    ]


def _record_attempt(scenario_id: str, category: str, is_correct: bool) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO command_trainer_attempts (scenario_id, category, is_correct) VALUES (?, ?, ?)",
            (scenario_id, category, 1 if is_correct else 0),
        )
        conn.commit()
    finally:
        conn.close()


def check_answer(scenario_id: str, selected: list[int]) -> dict:
    scenario = get_scenario(scenario_id)
    if scenario is None:
        return {"error": f"Unknown scenario: {scenario_id}"}

    correct = sorted(selected) == sorted(scenario["correct_answer"])
    _record_attempt(scenario_id, scenario["category"], correct)

    return {
        "scenario_id": scenario_id,
        "correct": correct,
        "correct_answer": scenario["correct_answer"],
        "explanation": scenario["explanation"],
        "wrong_answer_explanations": scenario.get("wrong_answer_explanations", {}),
    }


def get_stats() -> dict:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT category, COUNT(*) AS total, SUM(is_correct) AS correct
            FROM command_trainer_attempts
            GROUP BY category
            """
        ).fetchall()
    finally:
        conn.close()

    by_category = [
        {
            "category": row["category"],
            "total": row["total"],
            "correct": row["correct"] or 0,
            "accuracy": round((row["correct"] or 0) / row["total"], 3) if row["total"] else 0.0,
        }
        for row in rows
    ]
    total = sum(r["total"] for r in by_category)
    correct = sum(r["correct"] for r in by_category)
    return {
        "by_category": by_category,
        "total": total,
        "correct": correct,
        "accuracy": round(correct / total, 3) if total else 0.0,
    }
