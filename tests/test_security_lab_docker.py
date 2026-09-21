"""M17B Security Lab's isolated Docker environment tests. Symmetric with
`test_docker_lab.py` — this environment has no Docker daemon running, so the
graceful degradation parts are verified against the real environment.
"""

import pytest

from app.services import security_lab_docker


def test_is_docker_available_returns_bool_without_raising():
    assert isinstance(security_lab_docker.is_docker_available(), bool)


def test_compose_file_exists_and_is_isolated_from_replica_set_lab():
    assert security_lab_docker.COMPOSE_FILE.exists()
    content = security_lab_docker.COMPOSE_FILE.read_text(encoding="utf-8")

    assert "dba-trainer-security-lab" in content
    assert security_lab_docker.CONTAINER in content
    assert "--auth" in content
    # Offset from both M16C's replica set lab (27117-27119) and the local default port.
    assert "27217:27017" in content
    # container_name/volume must not overlap with M16C's replica set lab.
    assert "container_name: dba-trainer-mongodb1" not in content
    assert "mongodb1_data" not in content
    assert "trainer.db:/" not in content


def test_get_status_gracefully_handles_docker_unavailable(monkeypatch):
    monkeypatch.setattr(security_lab_docker, "is_docker_available", lambda timeout=5.0: False)
    result = security_lab_docker.get_status()
    assert result == {"docker_available": False, "running": False}


def test_start_lab_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(security_lab_docker, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(security_lab_docker.DockerUnavailableError):
        security_lab_docker.start_lab()


def test_reset_lab_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(security_lab_docker, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(security_lab_docker.DockerUnavailableError):
        security_lab_docker.reset_lab()


def test_run_mongosh_as_root_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(security_lab_docker, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(security_lab_docker.DockerUnavailableError):
        security_lab_docker.run_mongosh_as_root("print(1)")


def test_run_mongosh_as_user_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(security_lab_docker, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(security_lab_docker.DockerUnavailableError):
        security_lab_docker.run_mongosh_as_user("labReader", "pw", "print(1)")


@pytest.mark.skipif(not security_lab_docker.is_docker_available(), reason="Docker daemon not available in this environment")
def test_live_start_status_reset_round_trip():
    start_result = security_lab_docker.start_lab()
    assert start_result["ok"] is True

    status = security_lab_docker.get_status()
    assert status["docker_available"] is True

    reset_result = security_lab_docker.reset_lab()
    assert reset_result["ok"] is True
