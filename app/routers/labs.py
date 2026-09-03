"""M16B Practical Lab Framework API：Lab 目錄、單一 Lab 詳情、執行/驗證某個 step、
完成/重設進度。跟 Docker lab 本身的生命週期管理（start/stop/reset container）
是分開的端點，見 `app/routers/docker_lab.py`。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import lab_engine

router = APIRouter(prefix="/api/labs", tags=["labs"])


class RunStepRequest(BaseModel):
    params: dict = {}


@router.get("")
def list_labs():
    return {"labs": lab_engine.list_labs()}


@router.get("/{lab_id}")
def get_lab(lab_id: str):
    lab = lab_engine.get_lab(lab_id)
    if lab is None:
        raise HTTPException(status_code=404, detail=f"Unknown lab: {lab_id}")
    progress = lab_engine.get_progress(lab_id)
    return {**lab, "progress": progress}


@router.post("/{lab_id}/steps/{step_id}/run")
def run_step(lab_id: str, step_id: str, req: RunStepRequest):
    result = lab_engine.run_step(lab_id, step_id, req.params)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{lab_id}/complete")
def complete_lab(lab_id: str):
    if lab_engine.get_lab(lab_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown lab: {lab_id}")
    return lab_engine.mark_complete(lab_id)


@router.post("/{lab_id}/reset")
def reset_lab_progress(lab_id: str):
    """只重設這個 Lab 的完成度紀錄（lab_progress），不會動到 Docker
    container/volume——底層 Docker 環境的重設是 `/api/docker-lab/reset`。"""
    if lab_engine.get_lab(lab_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown lab: {lab_id}")
    return lab_engine.reset_progress(lab_id)
