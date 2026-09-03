"""M16C Docker Replica Set Lab 測試。

這個開發環境本身沒有 Docker daemon 在跑，所以：
- 「Docker 不可用時的優雅降級」是直接對真實環境驗證，不用 mock。
- 需要真的啟動/操作 container 的測試用 `pytest.mark.skipif` 跳過，不會讓整個
  pytest suite 失敗；如果之後在有 Docker 的機器上執行，這些測試會自動開始跑。

絕對不會呼叫 `reset_lab()`／`start_lab()` 之類會影響本機 Docker 資源的函式，
除非明確在 Docker 可用的分支下、針對這個 lab 自己的 compose project 操作。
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
    # Ports 錯開預設 27017，降低跟本機既有 MongoDB 衝突的機率。
    assert "27117:27017" in content
    assert "27118:27017" in content
    assert "27119:27017" in content
    # 三個 volume 各自獨立、名字帶編號，reset 時不會誤刪其他 Docker 資源。
    assert "mongodb1_data" in content
    assert "mongodb2_data" in content
    assert "mongodb3_data" in content
    # trainer.db 只應該出現在說明「跟這裡無關」的註解裡，不應該被實際掛成 volume 路徑
    # （真正的 volume 掛載一定會寫成 "trainer.db:/..." 這種形式）。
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
    """M17.5 對著真的 3-node replica set 驗證時發現：mongosh 的 print() 輸出是
    單一行、用 ';' 分隔 3 個 member 記錄（不是每個 member 各自一行）——舊寫法
    直接對整段輸出 split("|") 會把 3 個 member 的欄位混在一起，丟出
    `ValueError: too many values to unpack`。這個測試鎖住真實觀察到的輸出格式：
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
    """路由層必須接住 DockerUnavailableError、回傳結構化 {"ok": False, ...}——
    直接讓例外往上傳會在真實 HTTP 層變成 500，違反「不會拋 500 給前端」的原則。"""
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
    """只有在真的有 Docker 的機器上才會執行。啟動 lab → 確認至少一個 container
    起得來 → reset 乾淨收尾，確認 reset 不會影響任何非這個 compose project 的資源
    （這裡只斷言 reset 執行成功，不去檢查其他 Docker 資源，因為那超出這個 lab 的職責）。
    """
    start_result = docker_lab.start_lab()
    assert start_result["ok"] is True

    status = docker_lab.get_status()
    assert status["docker_available"] is True

    reset_result = docker_lab.reset_lab()
    assert reset_result["ok"] is True
