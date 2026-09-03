"""M16C：本機 Docker Replica Set Lab 的控制層。全部透過 `docker` CLI（`subprocess`）
操作，不需要新增 pymongo 之類的 Python 依賴——用 `docker exec <container> mongosh
--eval` 在容器內執行 mongosh 指令，因為容器之間本來就用 service name（mongodb1/2/3）
互相解析，這樣不需要處理「host 端要不要修改 hosts 檔案才能解析 replica set member
host」的問題。

安全原則（絕對不能違反）：
- 這裡的每一個操作都只作用在 `dba-trainer-lab` 這個 compose project（3 個
  `dba-trainer-mongodb*` 容器 + 各自獨立的 named volume），**完全不會碰
  `database/trainer.db`**——两者是完全不同的資料儲存，trainer.db 是本機檔案，
  這裡操作的是 Docker container 內的資料。
- `reset_lab()` 只會 `docker compose down -v` 這個 compose project 自己的 volume，
  不會影響本機任何其他 Docker 資源或其他 MongoDB 安裝。
- 所有函式都先呼叫 `is_docker_available()`，Docker daemon 沒開時一律回傳明確的
  「Docker unavailable」結果，不會讓整個 API/pytest 掛掉。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
COMPOSE_FILE = ROOT / "docker" / "replica-set" / "docker-compose.yml"
COMPOSE_PROJECT = "dba-trainer-lab"

CONTAINERS = ["dba-trainer-mongodb1", "dba-trainer-mongodb2", "dba-trainer-mongodb3"]
HOSTS = ["mongodb1:27017", "mongodb2:27017", "mongodb3:27017"]


class DockerUnavailableError(Exception):
    """Docker daemon 沒有在跑，或 docker CLI 不存在。"""


def is_docker_available(timeout: float = 25.0) -> bool:
    """M17.5 live 驗證時實測到：`docker info` 在 Docker Desktop 剛啟動、或
    compose 正在 pull image 造成 I/O 忙碌時，偶爾要 20 秒以上才回應（實測過一次
    22.5 秒），原本 5 秒的 timeout 會把「還在忙、但沒有真的掛掉」誤判成
    Docker 不可用。25 秒是留了緩衝的實測值，不是隨便選的數字。"""
    try:
        result = subprocess.run(
            ["docker", "info"], capture_output=True, timeout=timeout, text=True
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False


def _compose(*args: str, timeout: float = 180.0) -> subprocess.CompletedProcess:
    cmd = ["docker", "compose", "-p", COMPOSE_PROJECT, "-f", str(COMPOSE_FILE), *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _require_docker() -> None:
    if not is_docker_available():
        raise DockerUnavailableError(
            "Docker is not available. Start Docker Desktop (or the Docker daemon) and try again."
        )


def start_lab() -> dict:
    """`docker compose up -d`，並等三個節點都 healthy 之後由 `mongo-init` 這個
    one-shot service 自動跑 `rs.initiate()`（見 init-replica-set.js，idempotent）。
    這裡不主動等待 election 完成——呼叫端可以再打 `get_status()` 輪詢。
    """
    _require_docker()
    result = _compose("up", "-d", timeout=300)
    return {
        "ok": result.returncode == 0,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def stop_lab() -> dict:
    """停止容器但保留 volume（資料還在，下次 start 可以接續）。"""
    _require_docker()
    result = _compose("stop", timeout=60)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def reset_lab() -> dict:
    """`docker compose down -v`——只刪除這個 compose project 自己的 3 個 named
    volume（mongodb1_data/2/3），不會碰 trainer.db，也不會碰本機其他 Docker 資源。
    """
    _require_docker()
    result = _compose("down", "-v", timeout=60)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def _container_running(container: str) -> bool:
    result = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", container],
        capture_output=True, text=True, timeout=10,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def _exec_mongosh(container: str, js_expr: str, timeout: float = 15.0) -> subprocess.CompletedProcess:
    cmd = ["docker", "exec", container, "mongosh", "--quiet", "--eval", js_expr]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def get_status() -> dict:
    """回傳每個節點的執行狀態；如果至少一個節點在跑，額外查詢 rs.status() 取得
    real 的 PRIMARY/SECONDARY 狀態。不會拋例外——Docker 沒開、容器沒建立、
    replica set 還沒選出 primary，都回傳結構化結果讓呼叫端判斷，而不是 500。
    """
    if not is_docker_available():
        return {"docker_available": False, "containers": [], "members": [], "primary": None, "healthy": False}

    containers = []
    any_running = False
    for name in CONTAINERS:
        running = _container_running(name)
        containers.append({"name": name, "running": running})
        any_running = any_running or running

    if not any_running:
        return {"docker_available": True, "containers": containers, "members": [], "primary": None, "healthy": False}

    # 用第一個活著的容器查 rs.status()（member 之間用 service name 互相解析，
    # 從任何一個活著的節點查都拿得到全體成員的狀態）。
    probe_container = next((c["name"] for c in containers if c["running"]), None)
    js = (
        "try { "
        "const s = rs.status(); "
        "print(s.members.map(m => m.name + '|' + m.stateStr + '|' + m.health).join(';')); "
        "} catch (e) { print('NOT_INITIATED'); }"
    )
    members: list[dict] = []
    primary = None
    if probe_container:
        result = _exec_mongosh(probe_container, js)
        output = result.stdout.strip()
        if result.returncode == 0 and output and output != "NOT_INITIATED":
            # `output` 是單一行、用 ';' 分隔每個 member 記錄（不是每個 member 各自
            # 一行）——M17.5 對著真的 3-node replica set 驗證時才發現：舊寫法直接
            # 對整段輸出 split("|") 會把 3 個 member 的欄位全部混在一起解壓縮失敗
            # （ValueError: too many values to unpack）。
            for record in output.replace("\n", ";").split(";"):
                record = record.strip()
                if not record or "|" not in record:
                    continue
                host, state, health = record.split("|")
                members.append({"host": host, "state": state, "health": int(health)})
                if state == "PRIMARY":
                    primary = host

    healthy = len(members) == 3 and primary is not None and sum(1 for m in members if m["state"] == "SECONDARY") == 2
    return {
        "docker_available": True,
        "containers": containers,
        "members": members,
        "primary": primary,
        "healthy": healthy,
    }


def get_config() -> dict:
    """`rs.conf()` 的精簡版（每個 member 的 host/priority/votes/arbiterOnly），
    給 Lab 的「Inspect configuration」練習用。"""
    if not is_docker_available():
        return {"docker_available": False, "members": []}
    probe_container = next((c for c in CONTAINERS if _container_running(c)), None)
    if probe_container is None:
        return {"docker_available": True, "members": []}
    js = (
        "try { "
        "const c = rs.conf(); "
        "print(c.members.map(m => m.host + '|' + m.priority + '|' + m.votes + '|' + m.arbiterOnly).join(';')); "
        "} catch (e) { print('NOT_INITIATED'); }"
    )
    result = _exec_mongosh(probe_container, js)
    output = result.stdout.strip()
    members = []
    if result.returncode == 0 and output and output != "NOT_INITIATED":
        # 同 get_status()：輸出是單一行、用 ';' 分隔每個 member 記錄。
        for record in output.replace("\n", ";").split(";"):
            record = record.strip()
            if not record or "|" not in record:
                continue
            host, priority, votes, arbiter = record.split("|")
            members.append(
                {"host": host, "priority": float(priority), "votes": int(votes), "arbiter_only": arbiter == "true"}
            )
    return {"docker_available": True, "members": members}


def step_down_primary(freeze_seconds: int = 60) -> dict:
    """對目前的 Primary 執行 `rs.stepDown()`，觸發新一輪選舉。"""
    _require_docker()
    status = get_status()
    if not status["primary"]:
        return {"ok": False, "error": "No primary found — cannot step down."}
    primary_host = status["primary"]
    container = _host_to_container(primary_host)
    result = _exec_mongosh(container, f"rs.stepDown({freeze_seconds})")
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def stop_node(container: str) -> dict:
    _require_docker()
    if container not in CONTAINERS:
        return {"ok": False, "error": f"Unknown container: {container}"}
    result = subprocess.run(["docker", "stop", container], capture_output=True, text=True, timeout=30)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def start_node(container: str) -> dict:
    _require_docker()
    if container not in CONTAINERS:
        return {"ok": False, "error": f"Unknown container: {container}"}
    result = subprocess.run(["docker", "start", container], capture_output=True, text=True, timeout=30)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def replication_info(container: str | None = None) -> dict:
    """`rs.printReplicationInfo()` / `rs.printSecondaryReplicationInfo()` 的文字輸出，
    直接回傳原始文字給前端顯示（這兩個指令本來就是設計成印出人類可讀報表，不是拿來
    程式化解析的結構化資料）。"""
    if not is_docker_available():
        return {"docker_available": False, "primary_info": "", "secondary_info": ""}
    probe = container or next((c for c in CONTAINERS if _container_running(c)), None)
    if probe is None:
        return {"docker_available": True, "primary_info": "", "secondary_info": ""}
    primary_result = _exec_mongosh(probe, "rs.printReplicationInfo()")
    secondary_result = _exec_mongosh(probe, "rs.printSecondaryReplicationInfo()")
    return {
        "docker_available": True,
        "primary_info": primary_result.stdout.strip(),
        "secondary_info": secondary_result.stdout.strip(),
    }


def _host_to_container(host: str) -> str:
    """"mongodb1:27017" -> "dba-trainer-mongodb1"。"""
    name = host.split(":")[0]
    return f"dba-trainer-{name}"


def container_to_host(container: str) -> str:
    """"dba-trainer-mongodb1" -> "mongodb1:27017"（`_host_to_container` 的反向）。
    給 M18 Incident Simulator 用：使用者選了一個 container 當操作目標，但
    rs.remove()/rs.reconfig() 這類指令要的是 host:port 格式。"""
    name = container.replace("dba-trainer-", "")
    return f"{name}:27017"


def get_secondary_container() -> str | None:
    """給 M18 Incident Simulator 的情境佈署用：動態挑一個目前的 Secondary
    節點（不寫死是 mongodb2 還是 mongodb3，因為選舉結果不保證固定）。"""
    status = get_status()
    secondary = next((m for m in status.get("members", []) if m["state"] == "SECONDARY"), None)
    if secondary is None:
        return None
    return _host_to_container(secondary["host"])


def get_primary_container() -> str | None:
    """給 M17A/M17C 用：mongodump/mongorestore/寫入操作都必須對著目前的 Primary
    下，不能寫死某一個節點——因為 M16C 的 step-down 練習可能已經讓 Primary
    換過人。回傳 None 代表目前查不到 Primary（Docker 沒開、set 還沒 initiate、
    或正在選舉中）。"""
    status = get_status()
    if not status.get("primary"):
        return None
    return _host_to_container(status["primary"])


# ---------------------------------------------------------------------------
# 給 M17（Backup / Security / Performance Lab）用的通用執行原語。
# 跟上面 M16C 的 replica-set-specific 函式不同，這兩個是「執行任意一段 mongosh
# 指令 / 任意一個命令列工具」的通用介面，Lab 定義（labs/*.json）的 validation
# 只要給指令字串，不需要在 docker_lab.py 裡為每個 lab 各寫一個專屬函式。
# ---------------------------------------------------------------------------


def run_mongosh(container: str, js_expr: str, timeout: float = 20.0) -> dict:
    _require_docker()
    if container not in CONTAINERS:
        return {"ok": False, "error": f"Unknown container: {container}"}
    result = _exec_mongosh(container, js_expr, timeout=timeout)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def run_tool(container: str, tool: str, args: list[str], timeout: float = 60.0) -> dict:
    """執行 `mongodump` / `mongorestore` 這類命令列工具（不是 mongosh 指令），
    這兩個工具已經內建在官方 `mongo` image 裡，不需要另外安裝。"""
    _require_docker()
    if container not in CONTAINERS:
        return {"ok": False, "error": f"Unknown container: {container}"}
    if tool not in ("mongodump", "mongorestore"):
        return {"ok": False, "error": f"Unsupported tool: {tool}"}
    cmd = ["docker", "exec", container, tool, *args]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"{tool} timed out after {timeout}s"}
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}
