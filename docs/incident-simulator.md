# Incident Simulator (M18): Architecture, Scoring Model, Troubleshooting

Builds on the M16/M17 Docker Lab infrastructure described in
[`docs/practical-labs.md`](practical-labs.md).
This document covers only what M18 adds — the Incident Engine, 4 scenarios,
and the Practical DBA Evaluation — and does not repeat the Docker
environment setup/reset/troubleshooting already covered under M16/M17,
which applies to the Incident Simulator as-is (see "What's shared with the
Lab Framework" below).

## 1. What this is, and how it differs from the Lab Framework

The Lab Framework (M16B) is a **fixed-step**, guided exercise: each lab has a
predetermined sequence of steps that the user works through in order. The
Incident Simulator is **investigation-driven**: the user is presented with
a failure scenario and decides for themselves which observation (a
read-only diagnostic) to perform first, and whether to take a given action
(one that changes system state). There's no fixed order, the same
observation can be repeated, and the system records everything the user
did and in what order, producing a Post-Incident Review at the end.

The two deliberately share the same underlying Docker execution layer —
**there's no second architecture stacked on top**:

| | Lab Framework | Incident Simulator |
|---|---|---|
| Definition source | `labs/*.json` | `incidents/*.json` |
| Interaction model | Fixed, step-by-step | Free choice of observation/action |
| Execution layer | `app/services/lab_engine.py` | Directly imports and reuses `lab_engine._perform_action`/`_check_status`/`_check_config`/`_check_command` |
| Docker control | `docker_lab.py` / `security_lab_docker.py` | The same modules, the same Docker environments |
| Progress table | `lab_progress` (stores only current state) | `incident_attempts` (one row per attempt, with a full timeline) |
| Scoring | None | Practical DBA Evaluation (`app/services/incident_evaluation.py`) |

`app/services/incident_engine.py` adds only two pieces of logic that the
Lab Framework genuinely doesn't need:
- A dynamic-target sentinel for `initial_state.setup` (e.g. "the system
  automatically picks a Secondary to stop" — the Lab Framework's fixed
  steps never need this kind of "auto-pick a target" behavior).
- Substitution of the `{target_host}` placeholder in an action's `js` —
  used by actions where "the user picks a target node themselves" (e.g.
  `rs.remove('{target_host}')`). **This substitution only affects the `js`
  content, not which container the command actually runs in** — commands
  like `rs.remove()`/`rs.reconfig()` must always run against the Primary,
  never against the (possibly already-down) target node the user picked.
  This is a real bug that was caught and fixed during M18's live Docker
  validation (see below).

## 2. Incident definition schema (`incidents/*.json`)

```json
{
  "incident_id": "replset-member-down",
  "title": "...", "domain": "Replication", "difficulty": "medium",
  "requires_docker": true, "docker_backend": "replica-set",
  "scenario": "...", "symptoms": ["..."],
  "initial_state": { "description": "...", "setup": ["stop_a_secondary"] },
  "objectives": ["..."],
  "observations": [{ "observation_id": "...", "label": "...", "action": {...} }],
  "available_actions": [{ "action_id": "...", "label": "...", "action": {...}, "risk": "safe"|"risky", "requires_target": true|false }],
  "success_conditions": { "type": "status_check"|"config_check"|"command_check", "check": "...", ... },
  "correct_action_ids": ["..."], "risky_action_ids": ["..."],
  "min_observations_before_action": 1,
  "hints": ["..."],
  "debrief": { "root_cause": "...", "correct_approach": ["1. ...", "2. ..."], "notes": { "<action_id>": "why this action was wrong/unnecessary" } }
}
```

The shape of the `action` field under `observations`/`available_actions`
is identical to the Lab Framework's `action` field (see section 4 of
`practical-labs.md`), so the existing kind/js/container conventions used
by Labs can be reused as-is. The "answer key" fields —
`correct_action_ids`/`risky_action_ids`/`debrief`/`success_conditions` —
are never sent to the frontend (`incident_engine.public_incident()`
filters them out), so the user isn't spoiled the moment the page loads.

## 3. Practical DBA Evaluation (M18C)

`app/services/incident_evaluation.py` computes 6 assessments from the full
timeline of an attempt, **each with a written explanation of why it did or
didn't pass — never just a black-box score**:

1. **Diagnosis** — was at least one observation performed before the first action?
2. **Evidence Gathering** — did the number of observations reach `min_observations_before_action`?
3. **Correct Action** — was the action marked as correct for this incident performed?
4. **Avoided Unnecessary Risk** — was any action marked as risky performed?
5. **Verification** — was there an observation after the last action to confirm the result?
6. **Recovery** — were the `success_conditions` ultimately met?

This **explicitly does not claim to be an official MongoDB DBA competency
score** (`incident_evaluation.DISCLAIMER` is displayed verbatim on the
Post-Incident Review), and is entirely independent of the Certification
Readiness exam-score model (M15, `app/services/readiness.py`) — they share
no computation logic or tables.

## 4. What's shared with the Lab Framework (don't re-document this)

Docker environment setup (the replica-set lab's 3 nodes on ports
27117–27119, the security lab's separate `--auth` environment on port
27217), the graceful degradation in `docker_lab.py`/`security_lab_docker.py`
when Docker is unavailable, the three kinds of reset (Reset My Progress /
Reset Docker Environment / trainer.db being fully independent), and
troubleshooting (Docker not running, port conflicts, replica set unable to
elect a Primary) — all of this is covered in sections 3, 5, 6, and 7 of
[`docs/practical-labs.md`](practical-labs.md). The Incident Simulator
reuses it directly; there's no separate version of any of it.

## 5. Recommended reset order specific to Incidents

An incident's `initial_state.setup` **actively breaks the environment**
(stopping a node, adding a delayed-member config, etc.). If a previous
attempt was abandoned partway through, or the environment ended up in a
worse state than expected (e.g. a risky action was demonstrated and then
the incident was started again, stacking two rounds of breakage), the
recommended order is:

1. On the incident's page, click "Reset My Progress" (clears the attempt
   history for this incident).
2. On the incident's page, click "Reset Docker Environment" (rebuilds the
   underlying Docker nodes/accounts from scratch into a clean state).
3. Click "Start Incident" to begin again.

Doing only step 1 and skipping step 2 can leave a new attempt's
`initial_state.setup` stacking on top of an already-broken environment
(e.g. a previous attempt already stopped one node and never restarted it,
and this attempt stops another, dropping below majority). This isn't a bug
in the Incident Engine — it's an operational-ordering issue that was
actually encountered once during M18's live validation. It's a known,
expected situation with a clear fix, not a defect.

## 6. Known limitations

Same category of limitation as M16/M17 — this development environment has
no Docker daemon running persistently. All 4 M18 incidents **have been
fully validated end-to-end once against a real Docker environment** (see
the M18 entry in `docs/milestones.md`), including both the correct path
and at least one incorrect path, but long-term stability (e.g. dozens of
repeated runs, edge-case race conditions) has not been stress-tested over
an extended period.
