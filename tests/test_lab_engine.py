"""M16B Lab Framework tests: lab definition integrity, validation logic (pure
functions, no real Docker needed), graceful degradation when Docker is
unavailable, and lab_progress tracking.
"""

import pytest
from fastapi import HTTPException

from app.routers.labs import RunStepRequest, complete_lab, get_lab, list_labs, reset_lab_progress, run_step as router_run_step
from app.services import docker_lab, lab_engine

REQUIRED_REPLICA_SET_STEPS = [
    "identify-primary",
    "inspect-status",
    "inspect-config",
    "step-down-primary",
    "observe-election",
    "confirm-new-primary",
    "stop-secondary",
    "check-degraded-status",
    "restart-node",
    "verify-recovery",
]


def test_replica_set_lab_has_all_required_steps():
    lab = lab_engine.get_lab("replica-set-lab")
    assert lab is not None
    assert lab["requires_docker"] is True
    step_ids = [s["step_id"] for s in lab["steps"]]
    assert step_ids == REQUIRED_REPLICA_SET_STEPS


def test_every_step_has_expected_outcome_and_validation():
    lab = lab_engine.get_lab("replica-set-lab")
    for step in lab["steps"]:
        assert step["instructions"]
        assert step["expected_outcome"]
        assert step["validation"]["type"] in ("status_check", "config_check", "docker_action", "command_check")


# ---------------------------------------------------------------------------
# Pure validation logic (doesn't touch real Docker)
# ---------------------------------------------------------------------------

def test_check_status_exactly_one_primary():
    status = {
        "docker_available": True,
        "primary": "mongodb1:27017",
        "members": [
            {"host": "mongodb1:27017", "state": "PRIMARY", "health": 1},
            {"host": "mongodb2:27017", "state": "SECONDARY", "health": 1},
            {"host": "mongodb3:27017", "state": "SECONDARY", "health": 1},
        ],
    }
    passed, _ = lab_engine._check_status("exactly_one_primary", status, {})
    assert passed is True


def test_check_status_no_primary_fails():
    status = {"docker_available": True, "primary": None, "members": []}
    passed, message = lab_engine._check_status("exactly_one_primary", status, {})
    assert passed is False
    assert message


def test_check_status_docker_unavailable():
    status = {"docker_available": False, "members": [], "primary": None}
    passed, message = lab_engine._check_status("exactly_one_primary", status, {})
    assert passed is False
    assert "Docker" in message


def test_check_status_one_node_down_majority_ok():
    status = {
        "docker_available": True,
        "primary": "mongodb1:27017",
        "members": [
            {"host": "mongodb1:27017", "state": "PRIMARY", "health": 1},
            {"host": "mongodb2:27017", "state": "SECONDARY", "health": 0},
            {"host": "mongodb3:27017", "state": "SECONDARY", "health": 1},
        ],
    }
    passed, _ = lab_engine._check_status("one_node_down_majority_ok", status, {})
    assert passed is True


def test_check_status_primary_changed():
    status = {"docker_available": True, "primary": "mongodb2:27017", "members": []}
    passed, _ = lab_engine._check_status("primary_changed", status, {"previous_primary": "mongodb1:27017"})
    assert passed is True

    passed_same, _ = lab_engine._check_status("primary_changed", status, {"previous_primary": "mongodb2:27017"})
    assert passed_same is False


def test_check_config_uniform_voting_members():
    config = {
        "docker_available": True,
        "members": [
            {"host": "mongodb1:27017", "priority": 1.0, "votes": 1, "arbiter_only": False},
            {"host": "mongodb2:27017", "priority": 1.0, "votes": 1, "arbiter_only": False},
            {"host": "mongodb3:27017", "priority": 1.0, "votes": 1, "arbiter_only": False},
        ],
    }
    passed, _ = lab_engine._check_config("uniform_voting_members", config)
    assert passed is True


# ---------------------------------------------------------------------------
# run_step: graceful degradation when Docker is unavailable (this environment
# has no Docker daemon to begin with, but we still explicitly monkeypatch to
# make sure the test doesn't depend on the external environment).
# ---------------------------------------------------------------------------

def test_run_step_status_check_when_docker_unavailable(temp_db, monkeypatch):
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": False, "containers": [], "members": [], "primary": None, "healthy": False},
    )
    result = lab_engine.run_step("replica-set-lab", "identify-primary", {})
    assert result["passed"] is False
    assert "Docker" in result["message"]


def test_run_step_docker_action_when_docker_unavailable(temp_db, monkeypatch):
    def _raise():
        raise docker_lab.DockerUnavailableError("Docker is not available. Start Docker Desktop (or the Docker daemon) and try again.")

    monkeypatch.setattr(docker_lab, "get_status", lambda: {"docker_available": False, "primary": None, "members": []})
    monkeypatch.setattr(docker_lab, "step_down_primary", lambda: _raise())
    result = lab_engine.run_step("replica-set-lab", "step-down-primary", {})
    assert result["passed"] is False
    assert "Docker" in result["message"]


def test_run_step_step_down_primary_records_previous_primary(temp_db, monkeypatch):
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": True, "primary": "mongodb1:27017", "members": [], "containers": [], "healthy": False},
    )
    monkeypatch.setattr(docker_lab, "step_down_primary", lambda: {"ok": True, "stdout": "", "stderr": ""})
    result = lab_engine.run_step("replica-set-lab", "step-down-primary", {})
    assert result["passed"] is True
    assert result["previous_primary"] == "mongodb1:27017"


def test_run_step_stop_node_requires_container_param(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_status", lambda: {"docker_available": True, "primary": "mongodb1:27017", "members": []})
    result = lab_engine.run_step("replica-set-lab", "stop-secondary", {})
    assert result["passed"] is False


def test_run_step_stop_node_success(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_status", lambda: {"docker_available": True, "primary": "mongodb1:27017", "members": []})
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    result = lab_engine.run_step("replica-set-lab", "stop-secondary", {"container": "dba-trainer-mongodb2"})
    assert result["passed"] is True


def test_run_step_unknown_lab_returns_error(temp_db):
    result = lab_engine.run_step("no-such-lab", "step-1", {})
    assert "error" in result


def test_run_step_unknown_step_returns_error(temp_db):
    result = lab_engine.run_step("replica-set-lab", "no-such-step", {})
    assert "error" in result


# ---------------------------------------------------------------------------
# lab_progress tracking (doesn't touch Docker, pure DB)
# ---------------------------------------------------------------------------

def test_progress_lifecycle(temp_db, monkeypatch):
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": True, "primary": "mongodb1:27017", "members": [
            {"host": "mongodb1:27017", "state": "PRIMARY", "health": 1},
            {"host": "mongodb2:27017", "state": "SECONDARY", "health": 1},
            {"host": "mongodb3:27017", "state": "SECONDARY", "health": 1},
        ]},
    )

    initial = lab_engine.get_progress("replica-set-lab")
    assert initial["status"] == "not_started"
    assert initial["attempt_count"] == 0

    lab_engine.run_step("replica-set-lab", "identify-primary", {})
    in_progress = lab_engine.get_progress("replica-set-lab")
    assert in_progress["status"] == "in_progress"
    assert in_progress["attempt_count"] == 1

    completed = lab_engine.mark_complete("replica-set-lab")
    assert completed["status"] == "completed"
    assert completed["completed_at"] is not None

    reset = lab_engine.reset_progress("replica-set-lab")
    assert reset["status"] == "not_started"
    assert reset["attempt_count"] == 0


def test_lab_progress_table_isolated_from_question_bank(temp_db):
    from app.db.connection import get_connection

    lab_engine.mark_complete("replica-set-lab")
    conn = get_connection()
    try:
        mistake_count = conn.execute("SELECT COUNT(*) FROM mistake_book").fetchone()[0]
    finally:
        conn.close()
    assert mistake_count == 0


# ---------------------------------------------------------------------------
# Router layer
# ---------------------------------------------------------------------------

def test_router_list_and_get_lab(temp_db):
    labs = list_labs()["labs"]
    assert any(lab["lab_id"] == "replica-set-lab" for lab in labs)

    detail = get_lab("replica-set-lab")
    assert detail["progress"]["status"] == "not_started"


def test_router_get_lab_404(temp_db):
    with pytest.raises(HTTPException) as exc_info:
        get_lab("no-such-lab")
    assert exc_info.value.status_code == 404


def test_router_run_step_404_for_unknown_lab(temp_db):
    with pytest.raises(HTTPException) as exc_info:
        router_run_step("no-such-lab", "step-1", RunStepRequest(params={}))
    assert exc_info.value.status_code == 404


def test_router_complete_and_reset(temp_db):
    completed = complete_lab("replica-set-lab")
    assert completed["status"] == "completed"

    reset = reset_lab_progress("replica-set-lab")
    assert reset["status"] == "not_started"
