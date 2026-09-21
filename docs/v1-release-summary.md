# V1 Release Summary — MongoDB DBA Certification Trainer

This document is the formal closeout summary for V1 (M0-M19, including M17.5),
for anyone who reviews this project in the future or is deciding whether to
proceed with V2 (M20+). See [`docs/milestones.md`](milestones.md) for item-by-item
detail; this document only summarizes "what V1 actually built, to what degree it
was verified, and what's still missing."

## 1. V1 Feature Overview

**Question bank and exam preparation (M1-M9, M15)**
- A 165-question bank, 10 domains, 30 topics, 100% coverage of the 31 official
  objectives
- Quiz practice / Mistake Book / Weakness analysis / Daily Review / Mock Exam /
  Progress Dashboard
- AI Tutor (follow-up questions after answering; requires the user's own API key)
- Certification Readiness: an internal learning indicator
  (`Insufficient Evidence`/`Not Ready`/`Developing`/`Nearly Ready`/`Ready`),
  clearly labeled as not an official score

**Hands-on practice (M16-M18)**
- Command Trainer: 30 scenario-based MongoDB command exercises, entirely
  separate from the question bank
- 4 Practical Labs (against a local Docker MongoDB): Replica Set Operations,
  Backup & Restore, Security & Access Control, Query Performance
- 4 Incident Simulators (open-ended failure scenarios, not multiple choice):
  Replica Set Member Down, Replication Lag, Application Connection Failure
  (Auth/Authz), Slow Query / Missing Index — each with a Practical DBA
  Evaluation and Post-Incident Review

**Integration (M19)**
- Unified Practical DBA Readiness: combines the question bank, Command Trainer,
  Labs, Incidents, and Mistake Book into eight dimensions rolled up into one
  indicator
- Unified Dashboard: a single page showing overall learning status
- Personalized Next Action Engine: every recommendation comes with a "why"
- Practical DBA Report page: full dimensional breakdown plus a suggested
  training plan

## 2. Architecture

- **Backend**: FastAPI, with a pure-function service layer and a thin router
  layer; `app/services/*.py` modules import and reuse each other (for example,
  M19's `practical_readiness.py` calls existing functions in
  `readiness.py`/`command_trainer.py`/`lab_engine.py` directly rather than
  recomputing anything)
- **Database**: SQLite (standard-library `sqlite3`, no ORM). `database/schema.sql`
  is the single source of truth for the schema, with one idempotent migration
  script per milestone under `app/db/migrations/`
- **Frontend**: plain HTML/CSS/JS — `app/static/js/shell.js` (the app shell) +
  `app/static/js/ui.js` (shared components) + each page's own `*.js` file, with
  no framework and no build pipeline
- **Docker Lab environments**: two fully independent compose projects —
  `docker/replica-set/` (a 3-node replica set shared by M16C/M17A/M17C and most
  Incidents) and `docker/security-lab/` (a dedicated `--auth` environment used
  only by M17B/Incident 03) — see
  [`docs/practical-labs.md`](practical-labs.md) for details
- **Incident Engine**: deliberately reuses the Lab Framework's execution/
  verification primitives (see
  [`docs/incident-simulator.md`](incident-simulator.md)) rather than being a
  second, separate architecture
- **Dev tooling**: `scripts/dev_server.py` — a PID-scoped test-server start/stop
  tool, avoiding broad shutdown commands that could accidentally kill other
  local Python processes

See [`docs/architecture.md`](architecture.md) for detailed technology-choice
rationale.

## 3. Milestone Overview

| Milestone | Content | Status |
|---|---|---|
| M0-M8 | Data layer, question bank API, Quiz, Mistake Book, Weakness, Daily Review, Mock Exam, Dashboard | Done |
| M9-M13 | Official objective mapping, question bank expansion, question variants, AI Tutor | Done |
| M14/M14.5 | Full web UI rebuild | Done |
| M15 | Certification Readiness | Done |
| M16 | Command Trainer + Lab Framework + Docker Replica Set Lab | Done |
| M17 | Backup/Restore + Security + Performance Lab | Done |
| M17.5 | Live Docker Lab Validation (found and fixed 2 real bugs) | Done |
| Safety Hardening | PID-scoped dev server start/stop | Done |
| M18 | Incident Simulator (4 scenarios) + Closeout | Done |
| M19 | Unified Practical DBA Readiness + Dashboard integration | Done |

See [`docs/milestones.md`](milestones.md) for full detail.

## 4. Test Status

- **All 283 pytest tests pass, 0 skipped** (this is the final state when a local
  Docker daemon is available; without Docker, Docker-related live round-trip
  tests are automatically skipped, without affecting anything else)
- Every feature added in M16-M19 has both: pure-function logic tests (no Docker
  required) + a full end-to-end validation run against real Docker (done
  separately in each of M17.5, M18 Closeout, and M19)
- One end-to-end integration test
  (`test_learning_loop_integration.py`) verifies that the loop
  Dashboard → recommendation → hands-on practice → result feedback →
  recalculation actually holds together as a whole, rather than assuming
  integration works just because each system passes its own tests

## 5. Docker Validation Status

M16C/M17A/M17C (the 3-node replica set), M17B (the dedicated `--auth` Security
environment), and all 4 M18 Incidents have each been fully validated end-to-end
against a real Docker daemon (see the M17.5, M18 Closeout, and M19 entries in
`docs/milestones.md`), covering both the correct path and at least one
incorrect/risky path. During live validation, 3 bugs were found and fixed that
only surfaced against real Docker (`is_docker_available()`'s timeout being too
short; a parsing bug in `get_status()`/`get_config()` for multi-member output;
and `{target_host}` substitution mistakenly targeting the execution target
instead of the JS content target) — all have been fixed with regression tests
added.

## 6. Database Schema

See [`database/schema.sql`](../database/schema.sql) for the full definition and
[`docs/data-model.md`](data-model.md) for the design rationale. Tables present
at the end of V1:

| Table | Purpose | Added in |
|---|---|---|
| `topics`/`questions` | Certification question bank | M1 |
| `quiz_sessions`/`quiz_session_answers` | Quiz/Mock Exam attempt records | M3 |
| `mistake_book` | Mistake tracking | M4 |
| `tutor_conversations`/`tutor_messages` | AI Tutor conversation history | M13 |
| `command_trainer_attempts` | Command Trainer attempt records | M16 |
| `lab_progress` | Practical Lab completion status | M16 |
| `incident_attempts` | Incident attempt history + scoring | M18 |

M19's Practical DBA Readiness **added no new tables at all** — everything is
computed at runtime from the existing tables above.

## 7. Known Limitations

- The dimension weights for Practical DBA Readiness (Certification Knowledge
  25%, each of the other 6 items 12.5%) are a reasonable default set at design
  time, not calibrated from real user data
- The long-term stability of the Docker Lab/Incident environment (heavy repeated
  runs, extreme race conditions, many long-lived concurrent environments) has
  not been stress-tested — what has been verified is that "the correct
  end-to-end flow works," not that "it can run a thousand times without any
  anomaly"
- The investigation into Certification Readiness's official passing score/domain
  weighting concluded `NOT_VERIFIED_BY_US`/`NOT_OFFICIALLY_SPECIFIED` (see
  [`docs/certification-readiness-evidence.md`](certification-readiness-evidence.md))
  — MongoDB does not publish these numbers, so every score/level in this tool is
  its own internal indicator
- The AI Tutor requires the user to supply their own Anthropic API key; without
  one configured, the feature honestly displays "temporarily unavailable"
  without affecting anything else
- This is a single-user, local-only tool — there is no multi-user account
  system, no cloud deployment, and no production-grade error handling/
  monitoring. This is a deliberate scope decision, not an oversight

## 8. Possible M20+ Directions (unplanned, for reference only)

None of the following have been scoped in detail. Completing V1 doesn't mean any
of these will be done — they're just recorded here so that, if the project
continues, discussion of scope can start from this list:

- Expand the Incident Simulator with more scenarios (e.g., disk space
  exhaustion, an oplog window that's too small, index bloat, connection pool
  exhaustion)
- Make Practical DBA Readiness weights configurable (let users adjust weights
  based on what they care about)
- Longer-duration Docker Lab stability/stress testing
- Continued question bank expansion, deeper coverage of more official
  objectives
- Export/share learning reports (e.g., as PDF)

**All of these need their own scope discussion — they are not part of V1, and
should not be assumed to follow the existing milestone order.**
