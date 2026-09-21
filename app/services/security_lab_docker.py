"""M17B Security Lab's dedicated, standalone Docker environment control layer.

Deliberately kept as a completely separate compose project/container/volume/
port from the replica set lab shared by M16C/M17A/M17C (`app/services/docker_lab.py`) —
because the Security Lab needs to demonstrate real authentication failures and
SCRAM, this node must be started with `--auth` from the very beginning; if
`--auth` were added directly to the shared replica set, every existing,
already-tested mongosh/mongodump/mongorestore call in M16C/M17A/M17C would
need to additionally pass a username and password, which is a disproportionate
amount of blast radius and risk for the change (this was an architectural
decision confirmed with the user).

Safety principles are the same as docker_lab.py: every function checks
is_docker_available() first; reset only deletes this compose project's own
volume (security_data), and never touches `database/trainer.db` nor the
separate Docker environment used by M16C/M17A/M17C.

`ROOT_USERNAME`/`ROOT_PASSWORD` are just a fixed fake credential for local lab
demo purposes — not a real company credential, and should never be used on
any real system.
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
    """The Docker daemon isn't running, or the docker CLI doesn't exist."""


def is_docker_available(timeout: float = 25.0) -> bool:
    """Same reasoning as `docker_lab.is_docker_available()` (M17.5 live
    verification found that `docker info` can occasionally take 20+ seconds to
    respond) — a 5-second timeout would misclassify "still busy" as "unavailable"."""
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
    """Only deletes this compose project's own volume — never touches
    trainer.db, nor the replica set environment used by M16C/M17A/M17C."""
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
    """Connects using the bootstrapped root account (labadmin) to run a mongosh
    command — for operations that need admin privileges, like createUser/
    createRole/grantRolesToUser."""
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
    """Connects using the given (non-root) user credentials — used to
    demonstrate whether this user's privileges are sufficient, or to
    deliberately use the wrong password to demonstrate an authentication
    failure. The returned `ok`/`stderr` directly reflects mongosh's
    connection/execution result — a failure (e.g. Authentication failed / not
    authorized) is itself the teaching content this exercise is meant to
    surface, not an error in this function."""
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
