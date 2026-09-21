"""M16B Practical Lab Framework: reads labs defined in `labs/*.json`, runs each
step's action (if any), runs validation, and records overall lab progress in
the `lab_progress` table.

Deliberately kept fully separate from Command Trainer (`app/services/command_trainer.py`)
and the existing Certification Question Bank — this module only touches the
`lab_progress` table added in M16, never reads or writes `questions`/`topics`/
`quiz_sessions`/`mistake_book`, and is never read by the weakness/dashboard
stats logic.

Per-step completion state (which steps have run, and their results) is
deliberately NOT persisted to SQLite — that's just transient UI state for
"which step the user is currently on in this session", and the frontend can
keep it in page-level variables just fine (e.g. the previous_primary recorded
at step 4, passed along for step 6's validation). The database only records
progress that genuinely needs to survive across sessions — whether this lab
overall has been started/completed and how many times — to avoid over-designing
the schema just for step-level completion tracking.

Each lab specifies which Docker environment it operates against via the
`docker_backend` field (default `"replica-set"`) — M16C/M17A/M17C share the
3-node replica set managed by `docker_lab.py`; the M17B Security Lab instead
specifies `"security"`, operating against a fully separate environment managed
by `security_lab_docker.py` that's started with `--auth` from the very
beginning (the two Docker environments are isolated from each other; see the
module docstring in `security_lab_docker.py` for why).

The `action` field's shape depends on `docker_backend`:
- `"replica-set"`: a string (e.g. "step_down_primary"/"stop_node"/"start_node")
  maps directly to the same-named M16C-specific function in `docker_lab.py`;
  an object `{"kind": "mongosh"|"tool", ...}` is the generic command-execution
  primitive used by M17A/M17C, where the `container` field can be omitted or
  set to `"primary"` to dynamically resolve the current Primary at execution time.
- `"security"`: an object `{"kind": "mongosh_root"|"mongosh_user", ...}`,
  mapping respectively to `security_lab_docker.py`'s `run_mongosh_as_root`/
  `run_mongosh_as_user`.

There are four `validation.type` values: `status_check`/`config_check` (read-only,
no action required), `docker_action` (validation is just whether the action
itself succeeded), `command_check` (validates the action's text output, where
`check` can be `success_contains` or `failure_contains` — the latter is
specifically for steps that deliberately demonstrate an authentication/
authorization failure, where the failure itself is the expected outcome), and
`manual_confirm` (no state that can be auto-validated — a purely guided/
conceptual step that's considered done once the user has read it).
"""

from __future__ import annotations

import json
from pathlib import Path

from app.db.connection import get_connection
from app.services import docker_lab, security_lab_docker

ROOT = Path(__file__).resolve().parent.parent.parent
LABS_DIR = ROOT / "labs"


def load_labs() -> dict[str, dict]:
    labs: dict[str, dict] = {}
    for path in sorted(LABS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        labs[data["lab_id"]] = data
    return labs


def get_lab(lab_id: str) -> dict | None:
    return load_labs().get(lab_id)


def _find_step(lab: dict, step_id: str) -> dict | None:
    return next((s for s in lab.get("steps", []) if s["step_id"] == step_id), None)


# ---------------------------------------------------------------------------
# lab_progress: tracks state at the whole-lab level only, not per step.
# ---------------------------------------------------------------------------

def get_progress(lab_id: str) -> dict:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM lab_progress WHERE lab_id = ?", (lab_id,)).fetchone()
        if row is None:
            return {
                "lab_id": lab_id,
                "status": "not_started",
                "attempt_count": 0,
                "last_attempt_at": None,
                "completed_at": None,
            }
        return dict(row)
    finally:
        conn.close()


def _touch_progress(lab_id: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO lab_progress (lab_id, status, attempt_count, last_attempt_at)
            VALUES (?, 'in_progress', 1, datetime('now'))
            ON CONFLICT(lab_id) DO UPDATE SET
                status = CASE WHEN status = 'not_started' THEN 'in_progress' ELSE status END,
                attempt_count = attempt_count + 1,
                last_attempt_at = datetime('now')
            """,
            (lab_id,),
        )
        conn.commit()
    finally:
        conn.close()


def mark_complete(lab_id: str) -> dict:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO lab_progress (lab_id, status, attempt_count, last_attempt_at, completed_at)
            VALUES (?, 'completed', 1, datetime('now'), datetime('now'))
            ON CONFLICT(lab_id) DO UPDATE SET
                status = 'completed',
                completed_at = datetime('now')
            """,
            (lab_id,),
        )
        conn.commit()
    finally:
        conn.close()
    return get_progress(lab_id)


def reset_progress(lab_id: str) -> dict:
    """Only deletes this lab's progress record in `lab_progress` — this is a
    different thing from resetting the Docker lab itself (`docker_lab.reset_lab()`).
    This purely zeroes out completion tracking and never touches any Docker
    container/volume."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM lab_progress WHERE lab_id = ?", (lab_id,))
        conn.commit()
    finally:
        conn.close()
    return get_progress(lab_id)


def list_labs() -> list[dict]:
    labs = load_labs()
    result = []
    for lab_id, lab in labs.items():
        progress = get_progress(lab_id)
        result.append(
            {
                "lab_id": lab_id,
                "title": lab["title"],
                "domain": lab["domain"],
                "difficulty": lab["difficulty"],
                "requires_docker": lab.get("requires_docker", False),
                "step_count": len(lab.get("steps", [])),
                "status": progress["status"],
                "attempt_count": progress["attempt_count"],
                "completed_at": progress["completed_at"],
            }
        )
    return sorted(result, key=lambda r: r["lab_id"])


# ---------------------------------------------------------------------------
# Step execution and validation
# ---------------------------------------------------------------------------

def _resolve_container(params: dict, action: dict) -> str | None:
    """M17A/M17C actions usually don't hardcode a container — mongodump/mongorestore/
    write operations all need to target the "current" Primary, and the M16C
    step-down exercise may have already changed who the Primary is. Omitting
    the container, or explicitly writing "primary", both resolve dynamically
    at execution time.
    """
    container = params.get("container", action.get("container"))
    if container in (None, "primary"):
        return docker_lab.get_primary_container()
    return container


def _perform_action(lab: dict, step: dict, params: dict) -> dict | None:
    action = step.get("action")
    if action is None:
        return None

    backend = lab.get("docker_backend", "replica-set")

    if backend == "replica-set":
        if isinstance(action, str):
            if action == "step_down_primary":
                return docker_lab.step_down_primary()
            if action in ("stop_node", "start_node"):
                container = params.get("container")
                if not container:
                    return {"ok": False, "error": "Missing required parameter: container"}
                return getattr(docker_lab, action)(container)
            return {"ok": False, "error": f"Unsupported action: {action}"}

        if isinstance(action, dict):
            kind = action.get("kind")
            container = _resolve_container(params, action)
            if container is None:
                return {"ok": False, "error": "No Primary found — make sure the lab replica set is running and initiated."}
            if kind == "mongosh":
                return docker_lab.run_mongosh(container, action["js"])
            if kind == "tool":
                return docker_lab.run_tool(container, action["tool"], action.get("args", []))
            return {"ok": False, "error": f"Unsupported action kind: {kind}"}

        return {"ok": False, "error": f"Unrecognized action definition: {action!r}"}

    if backend == "security":
        if not isinstance(action, dict):
            return {"ok": False, "error": f"Unrecognized action definition: {action!r}"}
        kind = action.get("kind")
        if kind == "mongosh_root":
            return security_lab_docker.run_mongosh_as_root(action["js"])
        if kind == "mongosh_user":
            username = params.get("username", action.get("username"))
            password = params.get("password", action.get("password"))
            return security_lab_docker.run_mongosh_as_user(username, password, action["js"])
        return {"ok": False, "error": f"Unsupported security-lab action kind: {kind}"}

    return {"ok": False, "error": f"Unknown docker_backend: {backend}"}


def _check_status(check: str, status: dict, params: dict) -> tuple[bool, str]:
    if not status.get("docker_available"):
        return False, "Docker is not available. Start Docker Desktop (or the Docker daemon) and try again."

    members = status.get("members", [])

    if check == "exactly_one_primary":
        primaries = [m for m in members if m["state"] == "PRIMARY"]
        passed = status.get("primary") is not None and len(primaries) == 1
        return passed, (
            "Exactly one member reports PRIMARY."
            if passed
            else "No single PRIMARY found — the set may still be electing, or hasn't finished rs.initiate() yet."
        )

    if check == "all_members_present":
        passed = len(members) == 3
        return passed, (
            "All 3 members are reporting status."
            if passed
            else f"Only {len(members)} member(s) reporting — check that the lab replica set was started and initiated."
        )

    if check == "one_node_down_majority_ok":
        down = [m for m in members if m["health"] == 0]
        passed = status.get("primary") is not None and len(down) >= 1
        return passed, (
            "One member is unreachable but the set still has a Primary — the remaining majority keeps it functioning."
            if passed
            else "Expected exactly one member to be down with a Primary still elected among the rest."
        )

    if check == "all_healthy":
        passed = bool(status.get("healthy"))
        return passed, (
            "All 3 members are healthy: one Primary and two Secondaries."
            if passed
            else "Not all members are healthy yet — wait a few seconds for the restarted node to catch up and check again."
        )

    if check == "primary_changed":
        previous = params.get("previous_primary")
        current = status.get("primary")
        passed = bool(previous) and bool(current) and previous != current
        return passed, (
            f"Primary changed from {previous} to {current}."
            if passed
            else "Primary hasn't changed yet — wait a moment and check status again."
        )

    return False, f"Unknown status check: {check}"


def _check_config(check: str, config: dict) -> tuple[bool, str]:
    if not config.get("docker_available"):
        return False, "Docker is not available. Start Docker Desktop (or the Docker daemon) and try again."

    members = config.get("members", [])

    if check == "uniform_voting_members":
        passed = len(members) == 3 and all(
            m["priority"] == 1 and m["votes"] == 1 and not m["arbiter_only"] for m in members
        )
        return passed, (
            "All 3 members are configured uniformly (priority 1, votes 1, not an arbiter)."
            if passed
            else "Configuration not as expected — check that the set was initiated with the default 3-member config."
        )

    return False, f"Unknown config check: {check}"


def _check_command(action_result: dict | None, validation: dict) -> tuple[bool, str]:
    """`check` has two variants:
    - `success_contains` (default): the command must succeed, and its output
      (stdout+stderr) must contain the text specified by `expect`. Most lab
      steps use this.
    - `failure_contains`: the command must "fail", and the failure message must
      contain the text specified by `expect` — used for steps like M17B's
      Authentication/Authorization Failure demos, where the failure itself is
      the intended teaching outcome, not an error in this check.
    Both variants look at stdout+stderr combined, since CLI tools like
    mongodump/mongorestore tend to print progress/error messages to stderr,
    not stdout.
    """
    if action_result is None:
        return False, "No command was run for this step."

    check = validation.get("check", "success_contains")
    expect = validation.get("expect")
    combined = f"{action_result.get('stdout', '')}\n{action_result.get('stderr', '')}"
    ok = bool(action_result.get("ok"))

    if check == "success_contains":
        if not ok:
            return False, action_result.get("stderr") or action_result.get("error") or "Command failed."
        if expect and expect not in combined:
            return False, f"Command ran but its output did not contain the expected text: {expect!r}"
        return True, "Command ran successfully and produced the expected output."

    if check == "failure_contains":
        if ok:
            return False, "Expected this command to fail, but it succeeded — try again to see the failure."
        if expect and expect not in combined:
            return False, f"Command failed, but not with the expected error (looking for {expect!r})."
        return True, "Command failed exactly as expected — that's the security boundary this step demonstrates."

    return False, f"Unknown command check: {check}"


def run_step(lab_id: str, step_id: str, params: dict | None = None) -> dict:
    params = dict(params or {})
    lab = get_lab(lab_id)
    if lab is None:
        return {"error": f"Unknown lab: {lab_id}"}
    step = _find_step(lab, step_id)
    if step is None:
        return {"error": f"Unknown step: {step_id}"}

    extra: dict = {}
    if step.get("action") == "step_down_primary":
        # Record the current Primary before running step-down, so the
        # confirm-new-primary step can verify the new Primary differs from
        # the one before step-down.
        pre_status = docker_lab.get_status()
        extra["previous_primary"] = pre_status.get("primary")

    action_result = None
    if step.get("action"):
        try:
            action_result = _perform_action(lab, step, params)
        except (docker_lab.DockerUnavailableError, security_lab_docker.DockerUnavailableError) as e:
            result = {
                "step_id": step_id,
                "passed": False,
                "message": str(e),
                "expected_outcome": step["expected_outcome"],
                "raw": None,
            }
            result.update(extra)
            return result

    validation = step["validation"]
    vtype = validation["type"]
    check = validation.get("check")

    if vtype == "docker_action":
        passed = bool(action_result and action_result.get("ok"))
        message = (
            (action_result or {}).get("stderr")
            or (action_result or {}).get("error")
            or ("Action completed successfully." if passed else "Action failed.")
        )
        raw = action_result
    elif vtype == "status_check":
        raw = docker_lab.get_status()
        passed, message = _check_status(check, raw, params)
    elif vtype == "config_check":
        raw = docker_lab.get_config()
        passed, message = _check_config(check, raw)
    elif vtype == "command_check":
        raw = action_result
        passed, message = _check_command(action_result, validation)
    elif vtype == "manual_confirm":
        # A guided/conceptual step — there's no actual state that can be
        # auto-validated (e.g. it's purely explanatory text), so it's
        # considered complete once the user reads it and clicks "Run This Step".
        raw, passed = None, True
        message = validation.get("message", "Acknowledged.")
    else:
        raw, passed, message = None, False, f"Unknown validation type: {vtype}"

    _touch_progress(lab_id)

    result = {
        "step_id": step_id,
        "passed": passed,
        "message": message,
        "expected_outcome": step["expected_outcome"],
        "raw": raw,
    }
    result.update(extra)
    return result
