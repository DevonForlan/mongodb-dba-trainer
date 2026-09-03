"""M17B Security Lab 專用、獨立的 Docker 環境控制層。

跟 M16C/M17A/M17C 共用的 replica set lab（`app/services/docker_lab.py`）刻意
分開成完全獨立的 compose project/container/volume/port——因為 Security Lab
需要示範真的認證失敗與 SCRAM，這個節點必須從一開始就用 `--auth` 啟動；如果
直接把 `--auth` 加到共用的 replica set 上，會讓 M16C/M17A/M17C 既有、已測試
過的每一個 mongosh/mongodump/mongorestore 呼叫都需要額外帶使用者名稱密碼，
牽動範圍跟風險不成比例（這是跟使用者確認過的架構決策）。

安全原則跟 docker_lab.py 一致：所有函式先檢查 is_docker_available()；
reset 只刪除這個 compose project 自己的 volume（security_data），完全不會碰
`database/trainer.db`，也不會碰 M16C/M17A/M17C 用的另一個 Docker 環境。

`ROOT_USERNAME`/`ROOT_PASSWORD` 只是本機 lab 固定示範用的假帳密，不是真的
公司帳密，不應該用在任何真實系統上。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
COMPOSE_FILE = ROOT / "docker" / "security-lab" / "docker-compose.yml"
COMPOSE_PROJECT = "dba-trainer-security-lab"
CONTAINER = "dba-trainer-security"

ROOT_USERNAME = "labadmin"
ROOT_PASSWORD = "labadminpass123"


class DockerUnavailableError(Exception):
    """Docker daemon 沒有在跑，或 docker CLI 不存在。"""


def is_docker_available(timeout: float = 25.0) -> bool:
    """跟 `docker_lab.is_docker_available()` 同理（M17.5 live 驗證時實測到
    `docker info` 偶爾要 20 秒以上才回應）——5 秒 timeout 會把「還在忙」誤判成
    「不可用」。"""
    try:
        result = subprocess.run(["docker", "info"], capture_output=True, timeout=timeout, text=True)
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
    _require_docker()
    result = _compose("up", "-d", timeout=300)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def stop_lab() -> dict:
    _require_docker()
    result = _compose("stop", timeout=60)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def reset_lab() -> dict:
    """只刪除這個 compose project 自己的 volume，不會碰 trainer.db，也不會碰
    M16C/M17A/M17C 用的 replica set 環境。"""
    _require_docker()
    result = _compose("down", "-v", timeout=60)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def _container_running() -> bool:
    result = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", CONTAINER],
        capture_output=True, text=True, timeout=10,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def get_status() -> dict:
    if not is_docker_available():
        return {"docker_available": False, "running": False}
    return {"docker_available": True, "running": _container_running()}


def run_mongosh_as_root(js_expr: str, timeout: float = 20.0) -> dict:
    """用 bootstrap 好的 root 帳號（labadmin）連線執行 mongosh 指令——給
    createUser/createRole/grantRolesToUser 這類需要管理權限的操作用。"""
    _require_docker()
    cmd = [
        "docker", "exec", CONTAINER, "mongosh", "--quiet",
        "-u", ROOT_USERNAME, "-p", ROOT_PASSWORD, "--authenticationDatabase", "admin",
        "--eval", js_expr,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"mongosh timed out after {timeout}s"}
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def run_mongosh_as_user(username: str, password: str, js_expr: str, timeout: float = 20.0) -> dict:
    """用指定的（非 root）使用者帳密連線——用來示範「這個使用者的權限夠不夠」，
    或刻意用錯密碼示範認證失敗。回傳的 `ok`/`stderr` 直接反映 mongosh 的連線/
    執行結果，失敗（例如 Authentication failed / not authorized）本身就是這個
    練習要觀察的教學內容，不是這個函式的錯誤。"""
    _require_docker()
    cmd = [
        "docker", "exec", CONTAINER, "mongosh", "--quiet",
        "-u", username, "-p", password, "--authenticationDatabase", "admin",
        "--eval", js_expr,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"mongosh timed out after {timeout}s"}
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}
