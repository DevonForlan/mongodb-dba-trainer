"""M17B Security Lab 的獨立 Docker 環境控制端點——跟 `app/routers/docker_lab.py`
（M16C/M17A/M17C 共用的 replica set）是完全分開的一組端點，操作的是完全獨立的
Docker container/volume。不會拋 500；Docker 沒開時回傳結構化的
`{"ok": False, ...}` / `{"docker_available": False, ...}`。"""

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
    """只刪除這個 lab 自己的 volume，絕對不會碰 `database/trainer.db`，也不會
    碰 M16C/M17A/M17C 用的 replica set 環境。"""
    try:
        return security_lab_docker.reset_lab()
    except security_lab_docker.DockerUnavailableError as e:
        return {"ok": False, "error": str(e)}


@router.get("/status")
def status():
    return security_lab_docker.get_status()
