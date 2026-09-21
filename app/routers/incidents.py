"""M18 Incident Simulator API: scenario catalog, start, observe/act, resolve/abandon,
reset. Separate from the Lab Framework endpoints (`app/routers/labs.py`), but shares
the same underlying Docker execution/verification logic (see the notes in
`app/services/incident_engine.py`)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import incident_engine

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


class EntryRequest(BaseModel):
    params: dict = {}


@router.get("")
def list_incidents():
    return {"incidents": incident_engine.list_incidents()}


@router.get("/{incident_id}")
def get_incident(incident_id: str):
    incident = incident_engine.get_incident(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail=f"Unknown incident: {incident_id}")
    active = incident_engine.get_active_attempt(incident_id)
    latest = incident_engine.get_latest_attempt(incident_id)
    return {
        "incident": incident_engine.public_incident(incident),
        "active_attempt": active,
        "latest_attempt": latest,
    }


@router.post("/{incident_id}/start")
def start_incident(incident_id: str):
    result = incident_engine.start_incident(incident_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{incident_id}/observe/{observation_id}")
def observe(incident_id: str, observation_id: str, req: EntryRequest):
    result = incident_engine.observe(incident_id, observation_id, req.params)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{incident_id}/act/{action_id}")
def act(incident_id: str, action_id: str, req: EntryRequest):
    result = incident_engine.act(incident_id, action_id, req.params)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{incident_id}/resolve")
def resolve_incident(incident_id: str):
    result = incident_engine.resolve_incident(incident_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{incident_id}/abandon")
def abandon_incident(incident_id: str):
    result = incident_engine.abandon_incident(incident_id)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{incident_id}/reset")
def reset_incident(incident_id: str):
    if incident_engine.get_incident(incident_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown incident: {incident_id}")
    return incident_engine.reset_incident(incident_id)
