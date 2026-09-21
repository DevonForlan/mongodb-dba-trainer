# Practical DBA Labs (M16/M17): Architecture, Docker Setup, Reset, and Troubleshooting

Documentation for humans (and for whichever Claude Code session picks this
up next), covering the Command Trainer, the Lab Framework, and the three
Docker lab environments (Replica Set / Security / the Backup & Performance
labs that share the Replica Set environment).

## 1. What this is, and isn't

- **This is not** an extension of the certification question bank. The
  Command Trainer (scenario-based command practice) and the Lab Framework
  (hands-on work against a real MongoDB) are completely separate from
  `questions`/`quiz_sessions`/`mistake_book` — they have their own tables
  (`command_trainer_attempts`/`lab_progress`), are never read by
  Weakness/Dashboard/Readiness, and never contaminate those statistics.
- **This is not** official production training material — it's a local,
  single-user practice environment. Every Docker MongoDB instance is a
  local container; no lab ever connects to a real company or customer
  MongoDB.
- **`database/trainer.db` is never deleted or modified by any lab's reset
  action.** trainer.db is this tool's own learning-progress database,
  entirely separate storage from the MongoDB instances that labs operate
  on.

## 2. System components

```
command_trainer/*.json          ← M16A scenario-question source (Replica Set/Server/Diagnostics/
                                   Users & Roles/Index & Query/Backup, 30 questions)
app/services/command_trainer.py ← loading, scoring, statistics
app/routers/command_trainer.py  ← /api/command-trainer/*

labs/*.json                     ← M16B/M17 lab definitions (see schema below)
app/services/lab_engine.py      ← reads labs/*.json, runs validation, records lab_progress
app/routers/labs.py              ← /api/labs/*

docker/replica-set/             ← shared by M16C/M17A/M17C: a 3-node MongoDB replica set
app/services/docker_lab.py      ← controls the replica set above (via docker CLI subprocess)
app/routers/docker_lab.py       ← /api/docker-lab/*

docker/security-lab/            ← dedicated to M17B: a standalone single-node MongoDB (started with --auth)
app/services/security_lab_docker.py ← controls the standalone environment above
app/routers/security_lab_docker.py  ← /api/security-lab-docker/*

app/static/labs.html            ← lab catalog (Command Trainer entry point + 4 lab cards)
app/static/command-trainer.html ← Command Trainer answer page
app/static/lab-runner.html      ← generic step-by-step lab runner page (shared by all 4 labs)
```

## 3. Why there are two separate Docker environments

M16C (Replica Set practice), M17A (Backup/Restore), and M17C (Performance)
all share the same 3-node replica set (`docker/replica-set/`), because
they only need a MongoDB instance that can be operated with a plain
connection — no credential verification required.

M17B (Security & Access Control) needs to demonstrate **real**
authentication failures, authorization failures, and SCRAM, which means
that MongoDB node has to be started with `--auth` from the very
beginning. Adding `--auth` directly to the shared replica set would
require every existing, already-tested mongosh/mongodump/mongorestore call
in M16C/M17A/M17C to start passing a username and password — a scope of
change wildly disproportionate to the actual need. So M17B uses a
completely separate second Docker environment (`docker/security-lab/`, a
single node started with `--auth`, on port 27217).

The two environments' compose projects, containers, volumes, and ports
never overlap — running `docker compose down -v` in one has no effect on
the other.

| Environment | Compose Project | Container | Port | Used by |
|---|---|---|---|---|
| Replica Set Lab | `dba-trainer-lab` | `dba-trainer-mongodb1/2/3` | 27117/27118/27119 | M16C, M17A, M17C |
| Security Lab | `dba-trainer-security-lab` | `dba-trainer-security` | 27217 | M17B |

Ports are deliberately offset from the default 27017 to reduce the chance
of conflicting with an existing local MongoDB installation.

## 4. Lab definition schema (`labs/*.json`)

```json
{
  "lab_id": "replica-set-lab",
  "title": "...",
  "domain": "Replication",
  "difficulty": "medium",
  "objectives": ["..."],
  "prerequisites": ["..."],
  "requires_docker": true,
  "docker_backend": "replica-set",
  "steps": [
    {
      "step_id": "identify-primary",
      "title": "1. ...",
      "instructions": ["..."],
      "hints": ["..."],
      "expected_outcome": "...",
      "validation": { "type": "status_check", "check": "exactly_one_primary" },
      "action": null
    }
  ]
}
```

- `docker_backend`: `"replica-set"` (default) or `"security"`, determining
  which Docker environment the `action` runs against and which Python
  module executes it.
- `action` takes different shapes depending on the backend:
  - replica-set + a string (`"step_down_primary"`/`"stop_node"`/`"start_node"`):
    maps to M16C-specific functions in `docker_lab.py`.
  - replica-set + an object `{"kind": "mongosh"|"tool", "js"/"tool"+"args": ...}`:
    generic command execution; `container` can be omitted or set to
    `"primary"`, which is resolved dynamically at execution time (since
    the M16C step-down exercise may already have changed who the Primary
    is).
  - security + an object `{"kind": "mongosh_root"|"mongosh_user", ...}`:
    connects and executes using either the bootstrap root account or a
    specified regular user's credentials.
- `validation.type` has four kinds:
  - `status_check`/`config_check`: read-only (`rs.status()`/`rs.conf()`),
    doesn't require an `action`.
  - `docker_action`: validation is just "did the `action` itself succeed."
  - `command_check`: checks the text output of the `action` (stdout+stderr
    combined). `check` can be:
    - `success_contains` (default): the command must succeed, and its
      output must contain `expect`.
    - `failure_contains`: the command must **fail**, and the failure
      message must contain `expect` — used specifically for steps that
      deliberately demonstrate an authentication/authorization failure or
      a duplicate-key conflict, where failing is itself the expected
      teaching outcome.
  - `manual_confirm`: no automatically verifiable state — a purely
    guided/conceptual step (e.g. "authentication considerations", "SCRAM
    basics"). The user reads it and clicks "Run This Step" to mark it
    complete.
- **Per-step completion state is deliberately not persisted to the DB** —
  it's just transient UI state for "how far along this run is," left to
  the frontend page to remember on its own (e.g. the replica-set lab's
  step 4 remembers `previous_primary`, which is passed along for step 6's
  validation). The `lab_progress` table only records "has this lab overall
  been started/completed, and how many times."

## 5. How to start a Docker lab

Prerequisite: Docker Desktop (or another environment providing the
`docker`/`docker compose` CLI) installed and running locally.

1. Open `labs.html` and click into any lab (e.g. the Replica Set
   Operations Lab).
2. On the page, click "Start Lab" in the "Docker Lab Environment" card —
   this runs `docker compose -p <project> -f <compose file> up -d`.
   - The Replica Set Lab has an extra one-shot `mongo-init` service that
     automatically runs `rs.initiate()` once all three nodes are healthy
     (idempotent — re-running it doesn't error).
   - The Security Lab bootstraps a root account automatically via the
     official `mongo` image's `MONGO_INITDB_ROOT_USERNAME`/
     `MONGO_INITDB_ROOT_PASSWORD` environment variables
     (`labadmin`/`labadminpass123` — a fake credential pair for local
     demonstration only).
3. Click "Refresh Status" to confirm state (the Replica Set Lab shows
   Primary/Secondary; the Security Lab only shows whether the container is
   Running).
4. Click "Run This Step" for each step in order.

## 6. Reset: three different kinds of "reset" — don't conflate them

| Action | Scope | Does it touch trainer.db? |
|---|---|---|
| "Reset My Progress" on a lab page | Clears only that lab's one row in the `lab_progress` table | No (`database/trainer.db` itself isn't deleted, only one row in it is cleared) |
| "Reset Docker Environment" on a lab page | `docker compose down -v` — deletes only **that lab's own** named volume | Not at all — this data lives in a different container, an entirely different file from trainer.db |
| Manually deleting `database/trainer.db` | Deletes all learning progress (question-bank answer history, Mock Exam history, etc.) | This *is* touching trainer.db directly, and has nothing to do with labs — it should never be used as a way to "reset a lab" |

**Before doing anything involving lab schema/migrations, follow the same
convention established in M11–M16**: first run
`cp database/trainer.db database/trainer.db.bak-<timestamp>-pre-mXX`, then
run the migration.

## 7. Troubleshooting

**"Docker Unavailable" keeps showing**
Confirm Docker Desktop is actually running (`docker info` should succeed
in a terminal). Every Docker-related endpoint in this project returns a
structured `{"docker_available": false, ...}` / `{"ok": false, "error": "..."}`
when Docker isn't available — never an HTTP 500. If you see a 500, that's
a bug, not expected behavior.

**A port is already in use (27117/27118/27119/27217)**
These ports are deliberately offset from the default 27017, but if
something else on your machine happens to use this range, just edit the
relevant `docker-compose.yml` and change the host-side port on the left
(e.g. `"27117:27017"`) to a different number — the container-internal port
on the right (27017) doesn't need to change.

**Replica set never elects a Primary / `rs.status()` shows NOT_INITIATED**
Confirm the one-shot `mongo-init` container actually finished running
(`docker logs dba-trainer-mongo-init`). If queried before all three nodes
are fully healthy, `rs.status()` may briefly show no roles at all — this
is normal startup timing; wait a few seconds and click "Refresh Status"
again.

**mongodump/mongorestore can't find a Primary ("No Primary found")**
This means the Replica Set Lab genuinely has no Primary right now
(possibly still in an election, or none of the three nodes have come up).
mongodump/mongorestore-style write/read operations in M17A/M17C are
deliberately designed to **dynamically resolve the current Primary**
(never hardcoding a specific node), so once a Primary is elected, simply
clicking "Run This Step" again will automatically pick up the correct
node.

**Want to completely restart a Docker lab, volumes included**
Click "Reset Docker Environment" on that lab's page, or run manually:
```bash
docker compose -p dba-trainer-lab -f docker/replica-set/docker-compose.yml down -v
docker compose -p dba-trainer-security-lab -f docker/security-lab/docker-compose.yml down -v
```
Each of these two lines only affects its own lab environment — they're
independent of each other, and neither touches `database/trainer.db` in
any way.

**This development environment has no Docker at all — how can we be
confident the code is correct?**
Every "Docker unavailable" code path in `app/services/docker_lab.py`,
`app/services/security_lab_docker.py`, and `app/services/lab_engine.py`
has been validated against pytest running in this actual environment
(which genuinely has no Docker daemon) — not mocked. The decision logic
for all four `validation.type` kinds is also covered by pure-function
tests (feeding in fabricated `rs.status()`/`rs.conf()`/command output and
verifying the resulting judgment). However, actual 3-node replica set
initialization and elections, real mongodump/mongorestore execution, and
the Security Lab's `--auth` startup flow **have not yet been validated
end-to-end on a machine with real Docker** — this is a known limitation;
see the M16/M17 entries in `docs/milestones.md`.
