"""FastAPI application entry point.

Run: uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import (
    command_trainer,
    dashboard,
    docker_lab,
    incidents,
    labs,
    mistakes,
    mock_exam,
    practical_readiness,
    quiz,
    readiness,
    review,
    security_lab_docker,
    stats,
    topics,
    tutor,
    university,
)

app = FastAPI(title="MongoDB DBA Trainer")

app.include_router(topics.router)
app.include_router(quiz.router)
app.include_router(mistakes.router)
app.include_router(stats.router)
app.include_router(review.router)
app.include_router(mock_exam.router)
app.include_router(dashboard.router)
app.include_router(tutor.router)
app.include_router(readiness.router)
app.include_router(command_trainer.router)
app.include_router(labs.router)
app.include_router(docker_lab.router)
app.include_router(security_lab_docker.router)
app.include_router(incidents.router)
app.include_router(practical_readiness.router)
app.include_router(university.router)  # local-only University Review; never touches trainer.db

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
