# CLAUDE.md

Guidance for future Claude Code sessions working in this repo.

## What this project is

A personal MongoDB Associate DBA certification prep tool. It's built for a single user, not a multi-user team or a production system. See [`README.md`](README.md) for background and [`docs/architecture.md`](docs/architecture.md) for architecture decisions.

## Current status

M1–M8 (everything planned for V1) is complete. See [`docs/milestones.md`](docs/milestones.md) for the development sequence. Any new work after this belongs to V2+ planning and needs its scope discussed separately — don't assume it continues the V1 sequence.

## Technical boundaries (important — do not deviate)

- Backend: FastAPI. Do not introduce Django or Flask — that discussion is closed; don't revisit the framework choice.
- Database: SQLite, using the standard library's `sqlite3` with hand-written SQL. **Do not introduce SQLAlchemy or any other ORM** — this is a personal tool, and writing SQL directly is simpler and easier to follow.
- Frontend: plain HTML/CSS/JavaScript, served by FastAPI's `StaticFiles`. **Do not introduce React/Vue/Svelte** or any frontend framework or build pipeline (webpack/vite).
- Package management: `requirements.txt` is enough — do not introduce Poetry/uv/pipenv.

## Features explicitly out of scope (not planned for V1 or the foreseeable future, unless the user asks for them)

Docker Lab, a real MongoDB cluster, an AI Incident Simulator, automated MongoDB modification, external account login (OAuth, etc.), cloud deployment, a mobile app, a Discord bot, multi-user accounts/RBAC, splitting into microservices, Kubernetes.

If any of these keywords show up in a request, check with the user first on whether they actually want to expand the scope — don't default to implementing them.

## Data design principles

- Question bank and topic content live as JSON files in `curriculum/` and `questions/`, serving as the human-readable, version-controlled source of truth; they get imported into SQLite (`database/trainer.db`, not version-controlled) at runtime.
- Statistics (weakness analysis, progress) are preferably computed live from raw answer records via SQL views, rather than maintaining separate aggregate tables, unless there's an actual performance problem.
- Full table definitions live in [`database/schema.sql`](database/schema.sql), with design rationale in [`docs/data-model.md`](docs/data-model.md). When changing table structure, update both documents together.

## Development style

- This is a personal tool — there's no need to pre-design flexibility for hypothetical future needs (multi-user, cloud, production launch). Just make it good enough; avoid over-abstraction.
- When adding questions or topics, prefer editing the JSON files under `curriculum/` and `questions/` rather than writing raw SQL inserts.
