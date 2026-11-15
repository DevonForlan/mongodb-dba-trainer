# MongoDB DBA Certification Trainer

A personal prep tool for the **MongoDB Associate Database Administrator Certification**, aimed at both passing the exam and building real-world DBA skills.

> Current status: **M1–M8 (V1) fully complete** (question bank, quiz practice, scoring, mistake tracking, weakness analysis, daily review, mock exam, and progress dashboard are all working). Following V1, the project continued through **M9 Official Objective Mapping**, **M10 Curriculum Expansion**, **M11 Question Bank Expansion**, **M12 Question Variation & Randomization**, **M13 AI Tutor**, **M14/M14.5 Web UI Redesign**, and **M15 Certification Readiness** (all complete): `curriculum/topics.json` now defines a Domain→Topic→Objective structure of 10 domains and 30 topics; the question bank has **165 questions**, achieving **100% Objective Coverage** across 31 official objectives; all modes (Practice/Weak Review/Daily Review/Mock Exam) shuffle answer options randomly, and 32 pilot questions additionally draw from a pre-reviewed pool of wording variants/distractors; after answering, users can open the AI Tutor to keep asking follow-up questions about that item (disabled before submitting a Mock Exam) — this requires setting `AI_TUTOR_API_KEY` in `.env` to actually connect (see `.env.example`); the frontend is a productized interface built from an App Shell + design tokens (following the information hierarchy style of MongoDB Atlas/Support, without copying any official assets); and a new **Certification Readiness** feature (`/readiness.html`) provides an internal learning signal (`Insufficient Evidence`/`Not Ready`/`Developing`/`Nearly Ready`/`Ready`), explicitly labeled as **not an official score and not a pass probability** (MongoDB doesn't publish a passing score or per-domain weighting — see [`docs/certification-readiness-evidence.md`](docs/certification-readiness-evidence.md)).
>
> The first phase of V2 — **M16 Command Trainer + Lab Framework + Docker Replica Set Lab**, **M17 Backup/Restore + Security + Performance Lab**, **M17.5 Live Docker Validation**, **M18 Incident Simulator**, and **M19 Final Integration / DBA Readiness** (all complete, **marking the formal completion of V1** at this point) — added a **Command Trainer** (`/command-trainer.html`, 30 scenario-based MongoDB command exercises) kept entirely separate from the certification question bank; **Practical Labs** (`/labs.html`, 4 hands-on labs against a local Docker MongoDB — Replica Set Operations, Backup & Restore, Security & Access Control, and Query Performance); an **Incident Simulator** (`/incident-simulator.html`, 4 open-ended failure scenarios — not multiple choice; the user decides what to investigate and what actions to take, then reviews a Post-Incident Review afterward); and finally a **Practical DBA Report** (`/practical-readiness.html`) that combines the question bank, Command Trainer, Labs, Incidents, and the mistake log into a single **Practical DBA Readiness** signal (`Insufficient Evidence`/`Beginner`/`Developing`/`Nearly Ready`/`Ready`), with the Dashboard also showing a corresponding Recommended Next Action. All of this runs locally, is isolated, and can be reset — **none of it connects to any real or corporate MongoDB, and none of it touches `database/trainer.db`**. M17.5 and the M18 closeout fully validated every lab and incident end-to-end flow against a real Docker daemon.
> See [`docs/milestones.md`](docs/milestones.md), [`docs/v1-release-summary.md`](docs/v1-release-summary.md), [`docs/practical-labs.md`](docs/practical-labs.md), and [`docs/incident-simulator.md`](docs/incident-simulator.md) for details.
>
> **V1.1**: After a curriculum-inventory-driven question bank expansion (165→190 questions, see [`question-bank-expansion-plan.md`](docs/question-bank-expansion-plan.md)), the Practice Flow Improvement work added **Random Practice** (the Practice start page can skip choosing a domain and instead draw questions randomly from the entire certification question bank, reusing the existing quiz session/answering/mistake-log/weakness-analysis/review-scheduling/readiness flow rather than a separate quiz engine), and checked the 30 Command Trainer scenarios for coverage gaps against the Practice question bank, adding questions only where a real gap existed (190→**200** questions, see [`command-trainer-practice-gap-analysis.md`](docs/command-trainer-practice-gap-analysis.md)). **Command Trainer is now marked as an Optional Practical Feature / Deferred UX Improvement** — it stays as-is, won't be removed, and won't receive further UI/feature investment; the primary learning flow is now Practice + Compass + Labs/Incident.

## V1 feature scope

1. MongoDB DBA learning topic management
2. Question bank system
3. Quiz practice mode
4. Mistake tracking
5. Weakness analysis
6. Daily review
7. Mock exam
8. Progress dashboard

**Explicitly out of scope for V1**: Docker Lab, a real MongoDB cluster, an AI Incident Simulator, automated MongoDB modification, external account login, cloud deployment, a mobile app, a Discord bot, multi-user accounts/RBAC, microservices, Kubernetes. This is a local, single-user tool and doesn't aim for a production-grade architecture. (Docker Lab was later implemented in V2's M16/M17 — see below — but remains entirely local, isolated, and never connects to a real MongoDB.)

## V2 (M16–M19) feature scope

9. Command Trainer (`/command-trainer.html`) — scenario-based MongoDB command practice, kept entirely separate from the certification question bank
10. Practical Labs (`/labs.html`) — hands-on exercises against a local Docker MongoDB: Replica Set Operations, Backup & Restore, Security & Access Control, Query Performance
11. Incident Simulator (`/incident-simulator.html`) — open-ended DBA failure scenarios: Replica Set Member Down, Replication Lag, Application Connection Failure (Auth/Authz), Slow Query / Missing Index, with a Practical DBA Evaluation (not an official score) and a Post-Incident Review
12. Practical DBA Report (`/practical-readiness.html`) — a unified Practical DBA Readiness signal drawing on all of the above, with Strengths/Risks/Evidence Gaps, a personalized next action, and a simple suggested 7-day training plan; the Dashboard (`/dashboard.html`) also includes a condensed summary

**Still explicitly out of scope** (unless scope is discussed separately): a real MongoDB cluster, automated modification of any MongoDB outside local Docker, external account login, cloud deployment, a mobile app, a Discord bot, multi-user accounts/RBAC, microservices, Kubernetes.

## Tech stack

- Python + **FastAPI**
- **SQLite** (standard library `sqlite3`, no ORM)
- Plain HTML / CSS / JavaScript (no frontend framework): `app/static/css/{tokens,base,layout,components,pages}.css` + `app/static/js/{shell,ui}.js` (App Shell and shared components), with each page's own `*.js` handling only that page's logic
- Question bank and topics are JSON files acting as the version-controlled source of truth, imported into SQLite at runtime

See [`docs/architecture.md`](docs/architecture.md) for the rationale behind these choices.

## Directory structure

```
mongodb-dba-trainer/
├── CLAUDE.md          # Guidance for AI collaborators
├── README.md          # This file
├── app/                # FastAPI application
├── config/             # Centralized configuration (currently just the mock exam spec)
├── curriculum/         # Source JSON for learning topics
├── questions/          # Source JSON for the question bank
├── command_trainer/    # M16A Command Trainer scenario source JSON
├── labs/               # M16B/M17 lab definition source JSON
├── incidents/          # M18 Incident Simulator scenario definitions
├── docker/             # M16C/M17/M18 Docker environments (replica-set/ + security-lab/)
├── scripts/            # Dev helper tools (dev_server.py: PID-scoped test server start/stop)
├── progress/           # Progress export/backup files
├── database/           # SQLite schema and database file
├── tests/              # pytest tests
└── docs/                # Architecture, data model, and development milestone docs
```

## Document index

- [`docs/v1-release-summary.md`](docs/v1-release-summary.md) — **Formal V1 closeout summary**: feature overview, architecture, milestone list, test/Docker validation status, schema, known limitations, and direction for M20+
- [`docs/architecture.md`](docs/architecture.md) — System architecture and rationale for technology choices
- [`docs/data-model.md`](docs/data-model.md) — Table design notes
- [`database/schema.sql`](database/schema.sql) — SQLite table definitions
- [`docs/milestones.md`](docs/milestones.md) — V1 development sequence and acceptance criteria per phase
- [`docs/certification-sources.md`](docs/certification-sources.md) / [`docs/certification-objective-map.md`](docs/certification-objective-map.md) / [`docs/certification-coverage-gap.md`](docs/certification-coverage-gap.md) — M9 research into the official exam scope and current Objective Coverage status
- [`docs/curriculum-migration-plan.md`](docs/curriculum-migration-plan.md) — M10 Curriculum Expansion plan and actual outcomes
- [`docs/question-provenance-audit.md`](docs/question-provenance-audit.md) / [`docs/question-source-index.md`](docs/question-source-index.md) — M11 question bank provenance audit and the Objective → Question → Source lookup table
- [`docs/question-variation-review.md`](docs/question-variation-review.md) — M12 manual quality review notes for pilot variants
- [`docs/certification-readiness-evidence.md`](docs/certification-readiness-evidence.md) / [`docs/readiness-model.md`](docs/readiness-model.md) — M15 research notes on the official passing score/weighting and the rationale behind the internal Readiness formula
- [`docs/practical-labs.md`](docs/practical-labs.md) — M16/M17 Practical Labs architecture, Docker environment setup, reset procedure, and troubleshooting
- [`docs/incident-simulator.md`](docs/incident-simulator.md) — M18 Incident Engine architecture, the Practical DBA Evaluation model, and what it shares with the Lab Framework

## Getting started

```bash
pip install -r requirements.txt
python -m app.db.init_db     # create database/trainer.db
python -m app.db.seed        # import JSON from curriculum/ and questions/
uvicorn app.main:app --reload
```

On Windows, `start.bat` does the same without activating a venv: it picks the first working virtualenv (`.venv313`, then `.venv`), opens the dashboard and serves on port 8000 (`start.bat 8123` for another port). University Review (`/university.html`) reads local-only data from `local_data/mongodb_university/` and is fully separate from Certification Practice.

To enable the AI Tutor (M13), copy `.env.example` to `.env` and fill in a real `AI_TUTOR_API_KEY` (an Anthropic API key); without it, the AI Tutor will honestly show "AI Tutor is temporarily unavailable" without affecting any other feature.

Open http://127.0.0.1:8000/dashboard.html for overall prep progress, http://127.0.0.1:8000/readiness.html for a detailed Certification Readiness breakdown, http://127.0.0.1:8000/index.html to start a quiz,
http://127.0.0.1:8000/mistakes.html for the mistake log, http://127.0.0.1:8000/weakness.html for weakness analysis,
http://127.0.0.1:8000/review.html for daily review, http://127.0.0.1:8000/mock-exam.html to start a mock exam, and
http://127.0.0.1:8000/docs for interactive API docs.

The mock exam spec (question count, time limit, etc.) lives in [`config/exam_profile.json`](config/exam_profile.json) and can be edited directly.

http://127.0.0.1:8000/labs.html lists the Practical Labs catalog (Command Trainer + 4 Docker labs), http://127.0.0.1:8000/incident-simulator.html opens the Incident Simulator (4 open-ended failure scenarios), and http://127.0.0.1:8000/practical-readiness.html shows the Practical DBA Report combining all of the above sources. Docker-related pages require Docker Desktop (or any environment providing the `docker`/`docker compose` CLI) installed and running locally; without Docker, these pages show "Docker Unavailable" instead of erroring out, and the Command Trainer and other existing features are unaffected. See [`docs/practical-labs.md`](docs/practical-labs.md) and [`docs/incident-simulator.md`](docs/incident-simulator.md) for setup details and troubleshooting.

For development, to manually start a test server, use `python -m scripts.dev_server start` (starts in the background, PID recorded in `scripts/.dev-server.pid`) / `python -m scripts.dev_server stop` (stops only that PID, without affecting other Python processes on the machine) — don't use Windows' built-in process-name-based kill commands (e.g. `taskkill` with `/IM`), since those would also kill unrelated Python processes on the machine.

**V1 (M0–M19, including M17.5) is now fully and formally complete** — see [`docs/v1-release-summary.md`](docs/v1-release-summary.md). Any continuation (M20+) needs its scope planned and confirmed separately; it is not covered by the current [`docs/milestones.md`](docs/milestones.md).
