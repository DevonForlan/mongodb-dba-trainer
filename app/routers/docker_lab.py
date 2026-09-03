"""M16C Docker Replica Set Lab 的基礎設施控制端點：啟動/停止/重設整個本機
Docker replica set 環境、查詢目前狀態與設定。跟單一 Lab 練習的完成度追蹤
（`app/routers/labs.py`）是分開的——這裡管的是底層 3 個 MongoDB container
本身的生命週期，不是「使用者練習到第幾步」。

所有端點都不會拋 500 給前端；Docker 沒開時一律回傳結構化的
`{"ok": False, ...}` / `{"docker_available": False, ...}`，由前端顯示對應提示。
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
    """`docker compose down -v` — 只刪除這個 lab 自己的 3 個 volume，
    絕對不會碰 `database/trainer.db`。"""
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
