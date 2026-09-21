# System Architecture (V1)

## Overall Architecture

```
┌─────────────────────────────────────────────┐
│  Browser (single-machine use, localhost)      │
│  HTML + CSS + Vanilla JS                      │
│  (Quiz screen / Dashboard / Mistake Book UI)  │
└───────────────────┬───────────────────────────┘
                     │ HTTP (JSON)
┌───────────────────▼───────────────────────────┐
│  app/  — FastAPI                              │
│  ├─ Routes: topics / questions / quiz / progress │
│  ├─ Business logic: question generation, grading, │
│  │   weakness calculation, review scheduling   │
│  └─ Static file serving (frontend HTML/CSS/JS  │
│      served directly from here)                │
└───────────────────┬───────────────────────────┘
                     │ SQL (sqlite3)
┌───────────────────▼───────────────────────────┐
│  database/trainer.db  — single-file SQLite DB │
└─────────────────────────────────────────────┘

Source content (version-controlled, not read directly at runtime):
  curriculum/  — topic definition JSON (exam syllabus)
  questions/   — question bank source JSON
      │
      └─ app/db/seed.py (import script) writes → database/trainer.db
```

## Technology Choices and Rationale

| Item | Choice | Rationale |
|---|---|---|
| Backend framework | **FastAPI** | Built-in request/response type validation (Pydantic), well-suited to structured data like question banks and answer submissions; ships with interactive `/docs` API documentation, handy for solo debugging without installing extra packages |
| Database | **SQLite**, using the standard library `sqlite3`, no ORM | A single-machine, single-user personal tool doesn't need the complexity of an ORM like SQLAlchemy; writing SQL directly is more straightforward and easier to debug |
| Frontend | Plain **HTML/CSS/JavaScript**, served by FastAPI's `StaticFiles` | No need for a frontend framework like React/Vue or a build pipeline — a personal tool favors code that's readable and directly editable |
| Question bank/topic storage format | **JSON files (source) + SQLite (runtime)** | JSON is easy to edit by hand, add questions to, and track changes with git; SQLite is convenient for querying, aggregating stats, and scheduling |
| Package management | `requirements.txt` (no extra tooling like Poetry/uv) | Keeps dependencies minimal and the installation bar low |

## Directory Responsibilities

| Directory | Responsibility |
|---|---|
| `app/` | The FastAPI application itself: routes, business logic, static frontend files, DB access layer |
| `curriculum/` | Topic outline source files (JSON), corresponding to the MongoDB Associate DBA exam categories |
| `questions/` | Question bank source files (JSON), stored per topic |
| `database/` | `schema.sql` (table definitions) and the runtime-generated `trainer.db` (not version-controlled) |
| `progress/` | Export/backup files of user progress (e.g. weekly progress snapshot JSON), not the primary storage location — the primary data lives in `database/trainer.db` |
| `tests/` | pytest tests covering pure-logic functions such as question generation, grading, weakness calculation, and review scheduling |
| `docs/` | Design documents covering architecture, data model, development milestones, etc. |

## Explicitly Out of Scope (not done in V1)

Docker Lab, a real MongoDB cluster, an AI Incident Simulator, automated MongoDB modification, external account login, cloud deployment, a mobile app, a Discord bot, multi-user accounts/RBAC, microservices, Kubernetes. Should any of these become necessary in the future, they belong to a separate V2+ planning effort and do not affect the V1 architecture decisions.
