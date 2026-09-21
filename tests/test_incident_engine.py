"""M18A/B Incident Engine tests: structural integrity of the 4 incidents, state
transitions (start → observe/act → resolve/abandon → reset), invalid input, and
graceful degradation when Docker is unavailable. Uses a table (`incident_attempts`)
completely independent of the Lab Framework/Command Trainer/Certification Question Bank.
"""

import json

import pytest
from fastapi import HTTPException

from app.routers.incidents import (
    EntryRequest,
    act,
    get_incident as router_get_incident,
    list_incidents as router_list_incidents,
    observe,
    reset_incident as router_reset_incident,
    resolve_incident as router_resolve_incident,
    start_incident as router_start_incident,
)
from app.services import docker_lab, incident_engine, security_lab_docker

EXPECTED_INCIDENT_IDS = {
    "replset-member-down",
    "replication-lag",
    "auth-authz-failure",
    "slow-query-missing-index",
}


def test_all_incidents_load_with_required_fields():
    incidents = incident_engine.load_incidents()
    assert set(incidents.keys()) == EXPECTED_INCIDENT_IDS

    required_fields = [
        "incident_id", "title", "domain", "difficulty", "scenario", "symptoms",
        "initial_state", "objectives", "available_actions", "observations",
        "success_conditions", "correct_action_ids", "risky_action_ids", "hints", "debrief",
    ]
    for incident_id, incident in incidents.items():
        for field in required_fields:
            assert field in incident, f"{incident_id} missing field {field}"
        assert incident["debrief"]["root_cause"]
        assert incident["debrief"]["correct_approach"]
        # correct/risky action ids must actually reference real actions
        action_ids = {a["action_id"] for a in incident["available_actions"]}
        assert set(incident["correct_action_ids"]) <= action_ids
        assert set(incident["risky_action_ids"]) <= action_ids


def test_public_incident_hides_answers():
    incident = incident_engine.get_incident("replset-member-down")
    public = incident_engine.public_incident(incident)
    assert "debrief" not in public
    assert "correct_action_ids" not in public
    assert "risky_action_ids" not in public
    assert "success_conditions" not in public
    assert "initial_state" not in public
    assert public["observations"]
    assert public["available_actions"]


# ---------------------------------------------------------------------------
# State transitions (pure DB, mocked Docker)
# ---------------------------------------------------------------------------

def test_start_creates_in_progress_attempt_and_runs_setup(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": container, "stderr": ""})

    result = incident_engine.start_incident("replset-member-down")
    assert result["attempt"]["status"] == "in_progress"
    assert result["attempt"]["timeline"][0]["type"] == "setup"
    assert result["setup_ok"] is True


def test_start_twice_reuses_existing_active_attempt(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})

    first = incident_engine.start_incident("replset-member-down")
    second = incident_engine.start_incident("replset-member-down")
    assert first["attempt"]["id"] == second["attempt"]["id"]


def test_observe_before_start_returns_error(temp_db):
    result = incident_engine.observe("replset-member-down", "check-status", {})
    assert "error" in result


def test_observe_unknown_observation_id_returns_error(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    result = incident_engine.observe("replset-member-down", "no-such-observation", {})
    assert "error" in result


def test_unknown_incident_returns_error_everywhere(temp_db):
    assert "error" in incident_engine.start_incident("no-such-incident")
    assert "error" in incident_engine.observe("no-such-incident", "x", {})
    assert "error" in incident_engine.act("no-such-incident", "x", {})
    assert "error" in incident_engine.resolve_incident("no-such-incident")


def test_observe_and_act_append_to_timeline(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    monkeypatch.setattr(docker_lab, "run_mongosh", lambda container, js, timeout=20.0: {"ok": True, "stdout": "[]", "stderr": ""})

    incident_engine.start_incident("replset-member-down")
    obs_result = incident_engine.observe("replset-member-down", "check-status", {})
    assert "entry" in obs_result

    attempt = incident_engine.get_active_attempt("replset-member-down")
    types = [e["type"] for e in attempt["timeline"]]
    assert types == ["setup", "observe"]


def test_act_with_missing_required_target_reports_failure_not_crash(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    result = incident_engine.act("replset-member-down", "restart-member", {})
    assert result["entry"]["result"]["ok"] is False


def test_act_with_target_host_templating(temp_db, monkeypatch):
    """An action like rs.remove('{target_host}') must be able to convert the
    container the user selected into host:port and substitute it into the js,
    **but the actual target for running mongosh must be the Primary, not the
    target container the user selected** — that container is often exactly the
    member that "might be unreachable / is about to be removed", and a docker exec
    against it would fail. This is a real bug caught during M18 live Docker
    verification: the old code used the same container value directly as the exec
    target, and running rs.remove() against a node that had already been stopped
    reported "container ... is not running".
    """
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    captured = {}

    def fake_run_mongosh(container, js, timeout=20.0):
        captured["container"] = container
        captured["js"] = js
        return {"ok": True, "stdout": "", "stderr": ""}

    monkeypatch.setattr(docker_lab, "run_mongosh", fake_run_mongosh)
    monkeypatch.setattr(docker_lab, "get_primary_container", lambda: "dba-trainer-mongodb1")

    incident_engine.act("replset-member-down", "reconfig-remove-member", {"container": "dba-trainer-mongodb3"})
    assert "mongodb3:27017" in captured["js"]
    assert captured["container"] == "dba-trainer-mongodb1", "must exec against the Primary, not the (possibly down) target member"


def test_resolve_computes_evaluation_and_persists(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    monkeypatch.setattr(docker_lab, "run_mongosh", lambda container, js, timeout=20.0: {"ok": True, "stdout": "[]", "stderr": ""})
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": True, "primary": "mongodb1:27017", "healthy": True, "members": [
            {"host": "mongodb1:27017", "state": "PRIMARY", "health": 1},
            {"host": "mongodb2:27017", "state": "SECONDARY", "health": 1},
            {"host": "mongodb3:27017", "state": "SECONDARY", "health": 1},
        ]},
    )

    incident_engine.start_incident("replset-member-down")
    incident_engine.observe("replset-member-down", "check-status", {})

    result = incident_engine.resolve_incident("replset-member-down")
    assert result["attempt"]["status"] == "resolved"
    assert result["attempt"]["evaluation"]["resolved"] is True
    assert result["debrief"]["root_cause"]

    assert incident_engine.get_active_attempt("replset-member-down") is None


def test_resolve_without_active_attempt_returns_error(temp_db):
    result = incident_engine.resolve_incident("replset-member-down")
    assert "error" in result


def test_abandon_marks_status_abandoned(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    result = incident_engine.abandon_incident("replset-member-down")
    assert result["status"] == "abandoned"
    assert incident_engine.get_active_attempt("replset-member-down") is None


def test_reset_clears_all_attempts(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    incident_engine.reset_incident("replset-member-down")
    assert incident_engine.get_latest_attempt("replset-member-down") is None


def test_docker_unavailable_during_start_reports_error_not_crash(temp_db, monkeypatch):
    def _raise():
        raise docker_lab.DockerUnavailableError("Docker is not available. Start Docker Desktop (or the Docker daemon) and try again.")

    monkeypatch.setattr(docker_lab, "get_secondary_container", _raise)
    result = incident_engine.start_incident("replset-member-down")
    assert result["setup_ok"] is False
    assert "Docker" in result["attempt"]["timeline"][0]["result"]["error"]


def test_security_backend_incident_uses_security_lab_docker(temp_db, monkeypatch):
    captured = {}

    def fake_root(js, timeout=20.0):
        captured["setup_js"] = js
        return {"ok": True, "stdout": "setup complete", "stderr": ""}

    monkeypatch.setattr(security_lab_docker, "run_mongosh_as_root", fake_root)
    result = incident_engine.start_incident("auth-authz-failure")
    assert result["attempt"]["status"] == "in_progress"
    assert "setup_js" in captured


def test_incident_progress_isolated_from_lab_and_question_bank(temp_db, monkeypatch):
    from app.db.connection import get_connection

    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    incident_engine.start_incident("replset-member-down")

    conn = get_connection()
    try:
        lab_progress_count = conn.execute("SELECT COUNT(*) FROM lab_progress").fetchone()[0]
        mistake_count = conn.execute("SELECT COUNT(*) FROM mistake_book").fetchone()[0]
    finally:
        conn.close()
    assert lab_progress_count == 0
    assert mistake_count == 0


# ---------------------------------------------------------------------------
# Router layer
# ---------------------------------------------------------------------------

def test_router_list_and_get_incident(temp_db):
    incidents = router_list_incidents()["incidents"]
    assert len(incidents) == 4

    detail = router_get_incident("replset-member-down")
    assert detail["incident"]["incident_id"] == "replset-member-down"
    assert detail["active_attempt"] is None


def test_router_get_incident_404():
    with pytest.raises(HTTPException) as exc_info:
        router_get_incident("no-such-incident")
    assert exc_info.value.status_code == 404


def test_router_observe_400_when_not_started(temp_db):
    with pytest.raises(HTTPException) as exc_info:
        observe("replset-member-down", "check-status", EntryRequest(params={}))
    assert exc_info.value.status_code == 400


def test_router_full_flow_smoke(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    monkeypatch.setattr(docker_lab, "run_mongosh", lambda container, js, timeout=20.0: {"ok": True, "stdout": "[]", "stderr": ""})
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": True, "primary": "mongodb1:27017", "healthy": True, "members": []},
    )

    router_start_incident("replset-member-down")
    observe("replset-member-down", "check-status", EntryRequest(params={}))
    act("replset-member-down", "restart-member", EntryRequest(params={"container": "dba-trainer-mongodb2"}))
    result = router_resolve_incident("replset-member-down")
    assert result["attempt"]["status"] == "resolved"

    reset_result = router_reset_incident("replset-member-down")
    assert reset_result["status"] == "not_started"
