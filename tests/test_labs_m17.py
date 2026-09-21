"""M17A/M17B/M17C tests: structural integrity of the three new Labs, action
dispatch across Docker environments (replica-set backend vs security backend),
the two command_check semantics of success/failure, guided manual_confirm
steps, and dynamic Primary resolution.
"""

import pytest

from app.routers.security_lab_docker import available, reset, start, status, stop
from app.services import docker_lab, lab_engine, security_lab_docker as security_docker_service

REPLICA_SET_BACKEND_LABS = {"backup-restore-lab", "performance-lab"}
SECURITY_BACKEND_LABS = {"security-lab"}
VALID_VALIDATION_TYPES = {"status_check", "config_check", "docker_action", "command_check", "manual_confirm"}


def test_all_m17_labs_load_with_valid_schema():
    labs = lab_engine.load_labs()
    for lab_id in REPLICA_SET_BACKEND_LABS | SECURITY_BACKEND_LABS:
        assert lab_id in labs, f"missing lab {lab_id}"

    for lab_id, lab in labs.items():
        assert lab["objectives"]
        assert lab["prerequisites"]
        assert lab["steps"]
        for step in lab["steps"]:
            assert step["instructions"]
            assert step["hints"]
            assert step["expected_outcome"]
            assert step["validation"]["type"] in VALID_VALIDATION_TYPES


def test_backend_field_matches_expected_module():
    labs = lab_engine.load_labs()
    for lab_id in REPLICA_SET_BACKEND_LABS:
        assert labs[lab_id].get("docker_backend", "replica-set") == "replica-set"
    for lab_id in SECURITY_BACKEND_LABS:
        assert labs[lab_id]["docker_backend"] == "security"


def test_command_check_actions_reference_valid_kinds():
    labs = lab_engine.load_labs()
    for lab_id in REPLICA_SET_BACKEND_LABS:
        for step in labs[lab_id]["steps"]:
            action = step.get("action")
            if isinstance(action, dict):
                assert action["kind"] in ("mongosh", "tool")
    for lab_id in SECURITY_BACKEND_LABS:
        for step in labs[lab_id]["steps"]:
            action = step.get("action")
            if isinstance(action, dict):
                assert action["kind"] in ("mongosh_root", "mongosh_user")


# ---------------------------------------------------------------------------
# command_check semantics
# ---------------------------------------------------------------------------

def test_check_command_success_contains_pass():
    result = {"ok": True, "stdout": "", "stderr": "done dumping lab_backup_demo.inventory"}
    passed, _ = lab_engine._check_command(result, {"check": "success_contains", "expect": "lab_backup_demo.inventory"})
    assert passed is True


def test_check_command_success_contains_fails_when_not_ok():
    result = {"ok": False, "stdout": "", "stderr": "connection refused"}
    passed, message = lab_engine._check_command(result, {"check": "success_contains", "expect": "anything"})
    assert passed is False
    assert "connection refused" in message


def test_check_command_success_contains_fails_when_missing_expected_text():
    result = {"ok": True, "stdout": "", "stderr": "done dumping other_db.other_coll"}
    passed, _ = lab_engine._check_command(result, {"check": "success_contains", "expect": "lab_backup_demo.inventory"})
    assert passed is False


def test_check_command_failure_contains_pass_on_expected_error():
    result = {"ok": False, "stdout": "", "stderr": "E11000 duplicate key error"}
    passed, _ = lab_engine._check_command(result, {"check": "failure_contains", "expect": "E11000"})
    assert passed is True


def test_check_command_failure_contains_fails_if_command_actually_succeeded():
    result = {"ok": True, "stdout": "restored fine", "stderr": ""}
    passed, message = lab_engine._check_command(result, {"check": "failure_contains", "expect": "E11000"})
    assert passed is False
    assert "expected" in message.lower() or "succeeded" in message.lower()


def test_check_command_failure_contains_fails_on_wrong_error_text():
    result = {"ok": False, "stdout": "", "stderr": "some other unrelated error"}
    passed, _ = lab_engine._check_command(result, {"check": "failure_contains", "expect": "E11000"})
    assert passed is False


def test_check_command_none_action_result():
    passed, message = lab_engine._check_command(None, {"check": "success_contains", "expect": "x"})
    assert passed is False
    assert "No command" in message


# ---------------------------------------------------------------------------
# manual_confirm
# ---------------------------------------------------------------------------

def test_manual_confirm_step_passes_without_any_docker_call(temp_db, monkeypatch):
    def _boom(*args, **kwargs):
        raise AssertionError("manual_confirm steps must not call Docker")

    monkeypatch.setattr(docker_lab, "is_docker_available", _boom)
    monkeypatch.setattr(security_docker_service, "is_docker_available", _boom)

    result = lab_engine.run_step("backup-restore-lab", "authentication-considerations", {})
    assert result["passed"] is True

    result2 = lab_engine.run_step("security-lab", "scram-basics", {})
    assert result2["passed"] is True


# ---------------------------------------------------------------------------
# Dynamic Primary resolution (M17A/M17C use a "primary" sentinel, never a hardcoded container)
# ---------------------------------------------------------------------------

def test_seed_step_resolves_primary_container_dynamically(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_status", lambda: {"docker_available": True, "primary": "mongodb2:27017", "members": []})

    captured = {}

    def fake_run_mongosh(container, js, timeout=20.0):
        captured["container"] = container
        return {"ok": True, "stdout": "20", "stderr": ""}

    monkeypatch.setattr(docker_lab, "run_mongosh", fake_run_mongosh)

    result = lab_engine.run_step("backup-restore-lab", "seed-sample-data", {})
    assert result["passed"] is True
    assert captured["container"] == "dba-trainer-mongodb2"


def test_tool_action_fails_gracefully_when_no_primary(temp_db, monkeypatch):
    monkeypatch.setattr(docker_lab, "get_status", lambda: {"docker_available": True, "primary": None, "members": []})
    result = lab_engine.run_step("backup-restore-lab", "backup-full-database", {})
    assert result["passed"] is False


def test_docker_lab_get_primary_container(monkeypatch):
    monkeypatch.setattr(docker_lab, "get_status", lambda: {"primary": "mongodb3:27017"})
    assert docker_lab.get_primary_container() == "dba-trainer-mongodb3"

    monkeypatch.setattr(docker_lab, "get_status", lambda: {"primary": None})
    assert docker_lab.get_primary_container() is None


# ---------------------------------------------------------------------------
# Security backend dispatch
# ---------------------------------------------------------------------------

def test_security_lab_step_calls_mongosh_as_root(temp_db, monkeypatch):
    captured = {}

    def fake_run_root(js, timeout=20.0):
        captured["js"] = js
        return {"ok": True, "stdout": "user created: labReader", "stderr": ""}

    monkeypatch.setattr(security_docker_service, "run_mongosh_as_root", fake_run_root)
    result = lab_engine.run_step("security-lab", "create-user", {})
    assert result["passed"] is True
    assert "js" in captured


def test_security_lab_step_calls_mongosh_as_user_with_credentials(temp_db, monkeypatch):
    captured = {}

    def fake_run_user(username, password, js, timeout=20.0):
        captured["username"] = username
        captured["password"] = password
        return {"ok": False, "stdout": "", "stderr": "Authentication failed"}

    monkeypatch.setattr(security_docker_service, "run_mongosh_as_user", fake_run_user)
    result = lab_engine.run_step("security-lab", "authentication-failure", {})
    assert result["passed"] is True
    assert captured["username"] == "labReader"
    assert captured["password"] == "ThisIsTheWrongPassword"


def test_security_lab_docker_unavailable_returns_graceful_message(temp_db, monkeypatch):
    def _raise(*args, **kwargs):
        raise security_docker_service.DockerUnavailableError(
            "Docker is not available. Start Docker Desktop (or the Docker daemon) and try again."
        )

    monkeypatch.setattr(security_docker_service, "run_mongosh_as_root", _raise)
    result = lab_engine.run_step("security-lab", "create-user", {})
    assert result["passed"] is False
    assert "Docker" in result["message"]


# ---------------------------------------------------------------------------
# Router smoke tests (security-lab-docker)
# ---------------------------------------------------------------------------

def test_security_lab_docker_router_smoke(monkeypatch):
    monkeypatch.setattr(security_docker_service, "is_docker_available", lambda timeout=5.0: False)
    assert available() == {"docker_available": False}
    assert status() == {"docker_available": False, "running": False}

    # The router layer is responsible for catching DockerUnavailableError and turning it into a structured response — the HTTP layer never gets a 500.
    assert start()["ok"] is False
    assert stop()["ok"] is False
    assert reset()["ok"] is False
