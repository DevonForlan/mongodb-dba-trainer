"""M17B Security Lab 的獨立 Docker 環境測試。跟 `test_docker_lab.py` 對稱——
這個環境本身沒有 Docker daemon 在跑，優雅降級的部分是對真實環境驗證的。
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
    # 跟 M16C 的 replica set lab（27117-27119）與本機預設 port 都錯開。
    assert "27217:27017" in content
    # container_name/volume 都不應該跟 M16C 的 replica set lab 重疊。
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
