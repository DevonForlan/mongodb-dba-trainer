"""M16A Command Trainer API: scenario-based MongoDB command practice, with its own
endpoints and tables completely separate from the certification question bank (/api/quiz etc)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import command_trainer

router = APIRouter(prefix="/api/command-trainer", tags=["command-trainer"])


class AnswerRequest(BaseModel):
    scenario_id: str
    selected: list[int]


@router.get("/categories")
def get_categories():
    return {"categories": command_trainer.list_categories()}


@router.get("/scenarios")
def get_scenarios(category: str | None = None):
    return {"scenarios": command_trainer.list_scenarios(category)}


@router.post("/answer")
def answer(req: AnswerRequest):
    result = command_trainer.check_answer(req.scenario_id, req.selected)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/stats")
def get_stats():
    return command_trainer.get_stats()
