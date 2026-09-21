"""M16A Command Trainer tests: scenario data integrity, answer scoring,
stats aggregation, and full separation from the Certification Question Bank
(no shared tables)."""

import pytest
from fastapi import HTTPException

from app.routers.command_trainer import AnswerRequest, answer, get_categories, get_scenarios, get_stats
from app.services import command_trainer

EXPECTED_CATEGORIES = {
    "Replica Set",
    "Server",
    "Diagnostics",
    "Users & Roles",
    "Index & Query",
    "Backup",
}


def test_all_scenarios_have_valid_schema():
    scenarios = command_trainer.load_scenarios()
    assert len(scenarios) >= 30

    seen_ids = set()
    for s in scenarios:
        assert s["scenario_id"] not in seen_ids, f"duplicate scenario_id {s['scenario_id']}"
        seen_ids.add(s["scenario_id"])

        assert s["category"] in EXPECTED_CATEGORIES
        assert s["command_type"] in ("command_selection", "output_interpretation")
        assert s["difficulty"] in ("easy", "medium", "hard")
        assert len(s["options"]) == 4
        assert all(0 <= i < len(s["options"]) for i in s["correct_answer"])
        assert s["explanation"]
        for idx_str in s["wrong_answer_explanations"]:
            assert int(idx_str) not in s["correct_answer"]


def test_covers_all_six_categories():
    assert set(command_trainer.list_categories()) == EXPECTED_CATEGORIES


def test_list_scenarios_hides_answer_fields():
    scenarios = command_trainer.list_scenarios()
    for s in scenarios:
        assert "correct_answer" not in s
        assert "explanation" not in s


def test_list_scenarios_filters_by_category():
    replset_only = command_trainer.list_scenarios(category="Replica Set")
    assert replset_only
    assert all(s["category"] == "Replica Set" for s in replset_only)


def test_check_answer_records_attempt_and_scores_correctly(temp_db):
    scenario = command_trainer.load_scenarios()[0]

    correct_result = command_trainer.check_answer(scenario["scenario_id"], scenario["correct_answer"])
    assert correct_result["correct"] is True

    wrong_selection = [i for i in range(len(scenario["options"])) if i not in scenario["correct_answer"]][:1]
    wrong_result = command_trainer.check_answer(scenario["scenario_id"], wrong_selection)
    assert wrong_result["correct"] is False

    stats = command_trainer.get_stats()
    assert stats["total"] == 2
    assert stats["correct"] == 1


def test_check_answer_unknown_scenario_raises_via_router(temp_db):
    with pytest.raises(HTTPException) as exc_info:
        answer(AnswerRequest(scenario_id="NOPE-000", selected=[0]))
    assert exc_info.value.status_code == 404


def test_router_endpoints_smoke(temp_db):
    assert set(get_categories()["categories"]) == EXPECTED_CATEGORIES
    assert get_scenarios(category=None)["scenarios"]
    assert get_stats()["total"] == 0


def test_command_trainer_table_is_isolated_from_question_bank(temp_db):
    """The command_trainer_attempts table is completely independent from
    mistake_book/quiz_sessions — writing to the former should not affect any
    existing question bank statistics."""
    from app.db.connection import get_connection

    scenario = command_trainer.load_scenarios()[0]
    command_trainer.check_answer(scenario["scenario_id"], scenario["correct_answer"])

    conn = get_connection()
    try:
        mistake_count = conn.execute("SELECT COUNT(*) FROM mistake_book").fetchone()[0]
        session_count = conn.execute("SELECT COUNT(*) FROM quiz_sessions").fetchone()[0]
    finally:
        conn.close()
    assert mistake_count == 0
    assert session_count == 0
