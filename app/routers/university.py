"""University Review API — local-only, separate from Certification Practice.

Everything here reads/writes `local_data/mongodb_university/` only (via
app.services.university_store). It never touches trainer.db, so it cannot influence
Certification readiness / mastery / mock exam / weakness metrics.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import university_store as store

router = APIRouter(prefix="/api/university", tags=["university"])


class AnswerRequest(BaseModel):
    selected: list[str]


class ReviewedRequest(BaseModel):
    reviewed: bool = True


def _not_found():
    return HTTPException(status_code=404, detail="University question not found")


@router.get("/status")
def get_status():
    """Always 200: lets the UI show an empty/unavailable state instead of an error."""
    try:
        return store.status()
    except Exception as exc:  # corrupt DB etc. — UI must not crash
        return {"available": False, "reason": "error", "items": 0, "courses": 0, "detail": str(exc)[:200]}


@router.get("/courses")
def courses():
    return store.list_courses()


@router.get("/items")
def items(course: str | None = None, unit: str | None = None, lesson: str | None = None,
          status: str | None = None, q: str | None = None,
          limit: int = 200, offset: int = 0, provenance: str | None = None):  # clamped in the store
    try:
        return store.list_items(course, unit, lesson, status, q, limit, offset, provenance)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/random")
def random_item(course: str | None = None, unit: str | None = None, lesson: str | None = None,
                status: str | None = None, exclude: str | None = None, provenance: str | None = None):  # comma-separated fingerprints
    try:
        item = store.random_item(course, unit, lesson, status, [x for x in (exclude or "").split(",") if x], provenance)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if item is None:
        raise HTTPException(status_code=404, detail="No University questions match this filter")
    return item


@router.get("/progress")
def progress(course: str | None = None):
    return store.progress_summary(course)


@router.get("/items/{fingerprint}")
def item_detail(fingerprint: str):
    item = store.get_item(fingerprint)
    if item is None:
        raise _not_found()
    return item


@router.post("/items/{fingerprint}/answer")
def answer(fingerprint: str, body: AnswerRequest):
    try:
        res = store.submit_answer(fingerprint, body.selected)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if res is None:
        raise _not_found()
    return res


@router.post("/items/{fingerprint}/reveal")
def reveal(fingerprint: str):
    res = store.reveal(fingerprint)
    if res is None:
        raise _not_found()
    return res


@router.post("/items/{fingerprint}/reviewed")
def reviewed(fingerprint: str, body: ReviewedRequest):
    res = store.set_reviewed(fingerprint, body.reviewed)
    if res is None:
        raise _not_found()
    return res
