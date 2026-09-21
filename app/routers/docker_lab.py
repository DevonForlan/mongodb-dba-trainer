"""Infrastructure control endpoints for the M16C Docker Replica Set Lab: start/stop/reset
the whole local Docker replica set environment, and query its current status and config.
This is separate from progress tracking for individual lab exercises (`app/routers/labs.py`)
— what's managed here is the lifecycle of the 3 underlying MongoDB containers themselves,
not "which step the user has reached".

No endpoint here ever raises a 500 to the frontend; when Docker isn't running, they
all return a structured `{"ok": False, ...}` / `{"docker_available": False, ...}`,
and the frontend shows the corresponding message.
"""

from fastapi import APIRouter

from app.services import docker_lab

router = APIRouter(prefix="/api/docker-lab", tags=["docker-lab"])


@router.get("/available")
def available():
    return {"docker_available": docker_lab.is_docker_available()}


@router.get("/containers")
def containers():
    return {"containers": docker_lab.CONTAINERS}


@router.post("/start")
def start():
    try:
        return docker_lab.start_lab()
    except docker_lab.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.post("/stop")
def stop():
    try:
        return docker_lab.stop_lab()
    except docker_lab.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.post("/reset")
def reset():
    """`docker compose down -v` — only removes this lab's own 3 volumes,
    never touches `database/trainer.db`."""
    try:
        return docker_lab.reset_lab()
    except docker_lab.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.get("/status")
def status():
    return docker_lab.get_status()


@router.get("/config")
def config():
    return docker_lab.get_config()


@router.get("/replication-info")
def replication_info():
    return docker_lab.replication_info()
