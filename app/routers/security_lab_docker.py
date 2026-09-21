"""Control endpoints for M17B Security Lab's standalone Docker environment —
a completely separate set of endpoints from `app/routers/docker_lab.py` (the
shared replica set for M16C/M17A/M17C), operating on its own independent
Docker container/volume. Never raises a 500; when Docker isn't running it
returns a structured `{"ok": False, ...}` / `{"docker_available": False, ...}`."""

from fastapi import APIRouter

from app.services import security_lab_docker

router = APIRouter(prefix="/api/security-lab-docker", tags=["security-lab-docker"])


@router.get("/available")
def available():
    return {"docker_available": security_lab_docker.is_docker_available()}


@router.post("/start")
def start():
    try:
        return security_lab_docker.start_lab()
    except security_lab_docker.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.post("/stop")
def stop():
    try:
        return security_lab_docker.stop_lab()
    except security_lab_docker.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.post("/reset")
def reset():
    """Only deletes this lab's own volume — never touches `database/trainer.db`,
    and never touches the replica set environment used by M16C/M17A/M17C."""
    try:
        return security_lab_docker.reset_lab()
    except security_lab_docker.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.get("/status")
def status():
    return security_lab_docker.get_status()
