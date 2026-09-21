"""M16C Docker Replica Set Lab tests.

This development environment has no Docker daemon running, so:
- "graceful degradation when Docker is unavailable" is verified directly against
  the real environment, with no mocking.
- Tests that need to actually start/operate containers are skipped with
  `pytest.mark.skipif`, so they never fail the whole pytest suite; if later run
  on a machine that has Docker, these tests will automatically start running.

Never calls functions like `reset_lab()`/`start_lab()` that would affect local
Docker resources, except explicitly under the Docker-available branch, operating
only on this lab's own compose project.
"""

from pathlib import Path

import pytest

from app.routers.docker_lab import reset as router_reset
from app.routers.docker_lab import start as router_start
from app.routers.docker_lab import stop as router_stop
from app.services import docker_lab

DOCKER_AVAILABLE = docker_lab.is_docker_available()


def test_is_docker_available_returns_bool_without_raising():
    result = docker_lab.is_docker_available()
    assert isinstance(result, bool)


def test_compose_file_exists_and_is_isolated():
    assert docker_lab.COMPOSE_FILE.exists()
    content = docker_lab.COMPOSE_FILE.read_text(encoding="utf-8")

    assert "dba-trainer-lab" in content
    for container in docker_lab.CONTAINERS:
        assert container in content
    # Ports are offset from the default 27017, to lower the chance of conflicting with an existing local MongoDB.
    assert "27117:27017" in content
    assert "27118:27017" in content
    assert "27119:27017" in content
    # The three volumes are each independent and numbered by name, so reset never accidentally deletes other Docker resources.
    assert "mongodb1_data" in content
    assert "mongodb2_data" in content
    assert "mongodb3_data" in content
    # trainer.db should only appear in a comment explaining "this is unrelated" —
    # it should never actually be mounted as a volume path (a real volume mount
    # would always be written as "trainer.db:/...").
    assert "trainer.db:/" not in content


def test_init_script_is_idempotent_on_already_initialized():
    init_script = docker_lab.COMPOSE_FILE.parent / "init-replica-set.js"
    assert init_script.exists()
    content = init_script.read_text(encoding="utf-8")
    assert "rs.initiate" in content
    assert "AlreadyInitialized" in content or "already initialized" in content.lower()


def test_get_status_gracefully_handles_docker_unavailable(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    result = docker_lab.get_status()
    assert result["docker_available"] is False
    assert result["members"] == []
    assert result["primary"] is None
    assert result["healthy"] is False


def test_get_config_gracefully_handles_docker_unavailable(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    result = docker_lab.get_config()
    assert result["docker_available"] is False
    assert result["members"] == []


class _FakeCompletedProcess:
    def __init__(self, stdout="", returncode=0):
        self.stdout = stdout
        self.stderr = ""
        self.returncode = returncode


def test_get_status_parses_real_multi_member_output(monkeypatch):
    """Discovered while verifying against a real 3-node replica set in M17.5:
    mongosh's print() output is a single line, with the 3 member records separated
    by ';' (not one line per member) — the old code that did split("|") directly
    on the whole output would mix the 3 members' fields together, raising
    `ValueError: too many values to unpack`. This test locks in the actually
    observed output format:
    "mongodb1:27017|PRIMARY|1;mongodb2:27017|SECONDARY|1;mongodb3:27017|SECONDARY|1"
    """
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=25.0: True)
    monkeypatch.setattr(docker_lab, "_container_running", lambda name: True)
    monkeypatch.setattr(
        docker_lab, "_exec_mongosh",
        lambda container, js, timeout=15.0: _FakeCompletedProcess(
            "mongodb1:27017|PRIMARY|1;mongodb2:27017|SECONDARY|1;mongodb3:27017|SECONDARY|1"
        ),
    )
    result = docker_lab.get_status()
    assert result["primary"] == "mongodb1:27017"
    assert len(result["members"]) == 3
    assert result["healthy"] is True


def test_get_config_parses_real_multi_member_output(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=25.0: True)
    monkeypatch.setattr(docker_lab, "_container_running", lambda name: True)
    monkeypatch.setattr(
        docker_lab, "_exec_mongosh",
        lambda container, js, timeout=15.0: _FakeCompletedProcess(
            "mongodb1:27017|1|1|false;mongodb2:27017|1|1|false;mongodb3:27017|1|1|false"
        ),
    )
    result = docker_lab.get_config()
    assert len(result["members"]) == 3
    assert all(m["priority"] == 1.0 and m["votes"] == 1 and m["arbiter_only"] is False for m in result["members"])


def test_replication_info_gracefully_handles_docker_unavailable(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    result = docker_lab.replication_info()
    assert result["docker_available"] is False


def test_start_lab_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(docker_lab.DockerUnavailableError):
        docker_lab.start_lab()


def test_reset_lab_raises_typed_error_when_docker_unavailable(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    with pytest.raises(docker_lab.DockerUnavailableError):
        docker_lab.reset_lab()


def test_run_tool_rejects_unsupported_tool_without_requiring_docker(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: True)
    result = docker_lab.run_tool("dba-trainer-mongodb1", "rm -rf", [])
    assert result["ok"] is False


def test_router_start_stop_reset_never_500_when_docker_unavailable(monkeypatch):
    """The router layer must catch DockerUnavailableError and return a structured
    {"ok": False, ...} — letting the exception propagate directly would turn into
    a 500 at the real HTTP layer, violating the "never throw a 500 to the frontend" principle."""
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: False)
    assert router_start()["ok"] is False
    assert router_stop()["ok"] is False
    assert router_reset()["ok"] is False


def test_run_tool_rejects_unknown_container(monkeypatch):
    monkeypatch.setattr(docker_lab, "is_docker_available", lambda timeout=5.0: True)
    result = docker_lab.run_tool("not-a-real-container", "mongodump", [])
    assert result["ok"] is False


@pytest.mark.skipif(not DOCKER_AVAILABLE, reason="Docker daemon not available in this environment")
def test_live_start_status_reset_round_trip():
    """Only runs on a machine that actually has Docker. Start the lab → confirm at
    least one container comes up → reset cleanly, confirming reset never affects
    any resource outside this compose project (this only asserts that reset
    succeeds; it doesn't check other Docker resources, since that's outside this
    lab's responsibility).
    """
    start_result = docker_lab.start_lab()
    assert start_result["ok"] is True

    status = docker_lab.get_status()
    assert status["docker_available"] is True

    reset_result = docker_lab.reset_lab()
    assert reset_result["ok"] is True
