"""M16C: control layer for the local Docker Replica Set Lab. Everything goes
through the `docker` CLI (`subprocess`) — no need to add a Python dependency
like pymongo. mongosh commands run inside the containers via
`docker exec <container> mongosh --eval`, because containers already resolve
each other by service name (mongodb1/2/3), which sidesteps the whole "does the
host need to edit its hosts file to resolve a replica set member host"
problem.

Safety principles (must never be violated):
- Every operation here only affects the `dba-trainer-lab` compose project (3
  `dba-trainer-mongodb*` containers, each with its own named volume) —
  **it never touches `database/trainer.db`** at all. The two are completely
  separate data stores: trainer.db is a local file, while what's operated on
  here is data inside Docker containers.
- `reset_lab()` only runs `docker compose down -v` on this compose project's
  own volumes — it never affects any other local Docker resource or other
  MongoDB installation.
- Every function calls `is_docker_available()` first; when the Docker daemon
  isn't running, it always returns a clear "Docker unavailable" result instead
  of letting the whole API/pytest suite crash.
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
    """The Docker daemon isn't running, or the docker CLI doesn't exist."""


def is_docker_available(timeout: float = 25.0) -> bool:
    """Observed during M17.5 live verification: `docker info` can occasionally
    take 20+ seconds to respond (one measured case hit 22.5s) right after
    Docker Desktop starts up, or while compose is busy pulling images. The
    original 5-second timeout would misclassify "still busy but not actually
    down" as Docker being unavailable. 25 seconds is a measured value with
    margin built in, not an arbitrary number."""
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
    """`docker compose up -d`; once all three nodes are healthy, the one-shot
    `mongo-init` service automatically runs `rs.initiate()` (see
    init-replica-set.js, which is idempotent). This function doesn't actively
    wait for the election to finish — callers can poll `get_status()` instead.
    """
    _require_docker()
    result = _compose("up", "-d", timeout=300)
    return {
        "ok": result.returncode == 0,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def stop_lab() -> dict:
    """Stop the containers but keep the volumes (the data survives, so the next start can pick up where it left off)."""
    _require_docker()
    result = _compose("stop", timeout=60)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def reset_lab() -> dict:
    """`docker compose down -v` — only deletes this compose project's own 3
    named volumes (mongodb1_data/2/3); never touches trainer.db, and never
    touches any other local Docker resource.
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
    """Return each node's running status; if at least one node is up, also
    query rs.status() for the real PRIMARY/SECONDARY state. Never raises —
    whether Docker isn't running, the containers don't exist, or the replica
    set hasn't elected a primary yet, it always returns a structured result
    for the caller to interpret, instead of a 500.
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

    # Query rs.status() from the first alive container (members resolve each
    # other by service name, so querying any live node returns the state of
    # the whole membership).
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
            # `output` is a single line with each member record separated by
            # ';' (not one line per member) — this was only discovered while
            # verifying against a real 3-node replica set in M17.5: the old
            # code split the whole output on "|" directly, which mixed all 3
            # members' fields together and blew up unpacking
            # (ValueError: too many values to unpack).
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
    """A trimmed-down version of `rs.conf()` (each member's host/priority/votes/arbiterOnly), for the Lab's "Inspect configuration" exercise."""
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
        # Same as get_status(): the output is a single line with each member record separated by ';'.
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
    """Run `rs.stepDown()` on the current Primary, triggering a new election."""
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
    """The text output of `rs.printReplicationInfo()` /
    `rs.printSecondaryReplicationInfo()`, returned as raw text for the frontend
    to display directly (these two commands are designed to print
    human-readable reports, not structured data meant for programmatic parsing)."""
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
    """"mongodb1:27017" -> "dba-trainer-mongodb1"."""
    name = host.split(":")[0]
    return f"dba-trainer-{name}"


def container_to_host(container: str) -> str:
    """"dba-trainer-mongodb1" -> "mongodb1:27017" (the inverse of `_host_to_container`).
    Used by the M18 Incident Simulator: the user picks a container as the
    operation target, but commands like rs.remove()/rs.reconfig() need the
    host:port format."""
    name = container.replace("dba-trainer-", "")
    return f"{name}:27017"


def get_secondary_container() -> str | None:
    """Used by the M18 Incident Simulator's scenario setup: dynamically pick
    one of the current Secondary nodes (not hardcoded to mongodb2 or mongodb3,
    since election outcomes aren't guaranteed to be stable)."""
    status = get_status()
    secondary = next((m for m in status.get("members", []) if m["state"] == "SECONDARY"), None)
    if secondary is None:
        return None
    return _host_to_container(secondary["host"])


def get_primary_container() -> str | None:
    """Used by M17A/M17C: mongodump/mongorestore/write operations must always
    target the current Primary — never a hardcoded node, since the M16C
    step-down exercise may already have changed who the Primary is. Returns
    None if the Primary can't currently be determined (Docker isn't running,
    the set hasn't been initiated yet, or an election is in progress)."""
    status = get_status()
    if not status.get("primary"):
        return None
    return _host_to_container(status["primary"])


# ---------------------------------------------------------------------------
# Generic execution primitives used by M17 (Backup / Security / Performance
# Lab). Unlike the M16C replica-set-specific functions above, these two are a
# generic interface for "run an arbitrary mongosh command / an arbitrary
# command-line tool" — the validation in a lab definition (labs/*.json) just
# needs to supply a command string, so there's no need to write a dedicated
# function in docker_lab.py for every lab.
# ---------------------------------------------------------------------------


def run_mongosh(container: str, js_expr: str, timeout: float = 20.0) -> dict:
    _require_docker()
    if container not in CONTAINERS:
        return {"ok": False, "error": f"Unknown container: {container}"}
    result = _exec_mongosh(container, js_expr, timeout=timeout)
    return {"ok": result.returncode == 0, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def run_tool(container: str, tool: str, args: list[str], timeout: float = 60.0) -> dict:
    """Run command-line tools like `mongodump` / `mongorestore` (not mongosh
    commands) — these two tools are already built into the official `mongo`
    image, so no separate install is needed."""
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
