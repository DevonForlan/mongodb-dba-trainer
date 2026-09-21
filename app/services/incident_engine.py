"""M18 Incident Simulator: reads the failure scenarios defined in
`incidents/*.json`, deploys the initial failure state on start, lets the user
freely choose observations/actions (instead of following a fixed step-by-step
sequence like the Lab Framework), records the full action history, and
generates a Post-Incident Review at the end.

Deliberately reuses the execution primitives inside
`app/services/lab_engine.py` (`_perform_action`/`_check_status`/
`_check_config`/`_check_command`) rather than building a separate Docker
execution layer — an Incident's `action` field has the same shape as a Lab's
`action` field (`{"kind": "mongosh"|"tool"|"mongosh_root"|"mongosh_user"}`, or
the M16C strings `"step_down_primary"`/`"stop_node"`/`"start_node"`), and
`docker_backend` is the same set too (`"replica-set"` uses `docker_lab.py`,
`"security"` uses `security_lab_docker.py`). This module just swaps the
"fixed step-by-step" interaction model for "the user picks their own
observations/actions, and the system records them".

Where this differs from the Lab Framework: an Incident is investigative — which
observations/actions the user performed in a given attempt, and in what order,
is information the Post-Incident Review must be able to reproduce. So the full
timeline is stored in `incident_attempts.timeline_json` (one row per attempt),
rather than only keeping "the current state" the way `lab_progress` does. The
scoring logic (Practical DBA Evaluation, unrelated to Certification
Readiness's exam-score model) lives in `app/services/incident_evaluation.py`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.db.connection import get_connection
from app.services import docker_lab, incident_evaluation, security_lab_docker
from app.services.lab_engine import _check_command, _check_config, _check_status, _perform_action

ROOT = Path(__file__).resolve().parent.parent.parent
INCIDENTS_DIR = ROOT / "incidents"


def load_incidents() -> dict[str, dict]:
    incidents: dict[str, dict] = {}
    for path in sorted(INCIDENTS_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        incidents[data["incident_id"]] = data
    return incidents


def get_incident(incident_id: str) -> dict | None:
    return load_incidents().get(incident_id)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _find_entry(entries: list[dict], entry_id: str, id_key: str) -> dict | None:
    return next((e for e in entries if e[id_key] == entry_id), None)


# ---------------------------------------------------------------------------
# incident_attempts: one row per attempt, with the full timeline stored as JSON.
# ---------------------------------------------------------------------------

def _row_to_attempt(row) -> dict:
    d = dict(row)
    d["timeline"] = json.loads(d.pop("timeline_json") or "[]")
    evaluation_json = d.pop("evaluation_json")
    d["evaluation"] = json.loads(evaluation_json) if evaluation_json else None
    return d


def get_active_attempt(incident_id: str) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM incident_attempts WHERE incident_id = ? AND status = 'in_progress' ORDER BY id DESC LIMIT 1",
            (incident_id,),
        ).fetchone()
        return _row_to_attempt(row) if row else None
    finally:
        conn.close()


def get_latest_attempt(incident_id: str) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM incident_attempts WHERE incident_id = ? ORDER BY id DESC LIMIT 1",
            (incident_id,),
        ).fetchone()
        return _row_to_attempt(row) if row else None
    finally:
        conn.close()


def _save_timeline(attempt_id: int, timeline: list[dict]) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE incident_attempts SET timeline_json = ? WHERE id = ?",
            (json.dumps(timeline), attempt_id),
        )
        conn.commit()
    finally:
        conn.close()


def list_incidents() -> list[dict]:
    incidents = load_incidents()
    result = []
    for incident_id, incident in incidents.items():
        latest = get_latest_attempt(incident_id)
        result.append(
            {
                "incident_id": incident_id,
                "title": incident["title"],
                "domain": incident["domain"],
                "difficulty": incident["difficulty"],
                "requires_docker": incident.get("requires_docker", False),
                "status": latest["status"] if latest else "not_started",
                "resolved": bool(latest and latest.get("evaluation") and latest["evaluation"].get("resolved")),
            }
        )
    return sorted(result, key=lambda r: r["incident_id"])


def reset_incident(incident_id: str) -> dict:
    """Clear all attempt history for this incident, resetting it to
    not_started. This never touches the Docker container/volume — resetting
    the underlying Docker environment is still done through the existing
    `/api/docker-lab/reset` / `/api/security-lab-docker/reset`."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM incident_attempts WHERE incident_id = ?", (incident_id,))
        conn.commit()
    finally:
        conn.close()
    return {"incident_id": incident_id, "status": "not_started"}


# ---------------------------------------------------------------------------
# Start / observe / act / resolve / abandon
# ---------------------------------------------------------------------------

def _configure_secondary_delay(delay_seconds: int = 30) -> dict:
    """Specific to Incident 02's scenario setup: dynamically pick a Secondary
    and reconfig it into a delayed member (secondaryDelaySecs plus
    priority/votes zeroed out, which is MongoDB's hard requirement for a
    delayed member). This is a real rs.reconfig(), not a simulated delay. The
    Lab Framework doesn't need this "system auto-picks the target" logic, so
    it lives here instead of in lab_engine.py."""
    secondary = docker_lab.get_secondary_container()
    if secondary is None:
        return {"ok": False, "error": "No Secondary member found to configure a delay on."}
    host = docker_lab.container_to_host(secondary)
    js = (
        "const cfg = rs.conf(); "
        f"const idx = cfg.members.findIndex(m => m.host === '{host}'); "
        f"cfg.members[idx].secondaryDelaySecs = {delay_seconds}; "
        "cfg.members[idx].priority = 0; "
        "cfg.members[idx].votes = 0; "
        "cfg.version += 1; "
        "printjson(rs.reconfig(cfg));"
    )
    primary = docker_lab.get_primary_container()
    if primary is None:
        return {"ok": False, "error": "No Primary found — cannot reconfigure."}
    return docker_lab.run_mongosh(primary, js)


# Special sentinels used by Incident scenario setup (`initial_state.setup`) —
# these are "system auto-picks the target" dynamic logic that the Lab
# Framework's fixed steps don't need, so instead of stuffing them into
# lab_engine._perform_action(), each maps to its own small function.
_SETUP_SENTINELS = {
    "stop_a_secondary": lambda: (
        docker_lab.stop_node(docker_lab.get_secondary_container())
        if docker_lab.get_secondary_container()
        else {"ok": False, "error": "No Secondary member found to stop."}
    ),
    "configure_secondary_delay": _configure_secondary_delay,
}


def _run_incident_action(incident: dict, action_def: dict, params: dict) -> dict | None:
    """Wrap the incident's `docker_backend` plus an observation/action
    definition's `action` field into the shape lab_engine._perform_action()
    understands, and reuse it directly — without reimplementing a separate
    Docker execution layer. This additionally supports two things the Lab
    Framework doesn't need:
    - The dynamic target sentinels in `initial_state.setup` (see `_SETUP_SENTINELS`).
    - If the action's `js` contains a `{target_host}` placeholder, substitute
      it with `params["container"]` converted to a host:port string — used by
      actions where the user picks their own target node (e.g.
      rs.remove('{target_host}')).
    """
    action = action_def.get("action")
    if action is None:
        return None

    if isinstance(action, str) and action in _SETUP_SENTINELS:
        return _SETUP_SENTINELS[action]()

    if isinstance(action, dict) and "js" in action and "{target_host}" in action["js"]:
        container = params.get("container")
        if not container:
            return {"ok": False, "error": "Missing required parameter: container"}
        action = {**action, "js": action["js"].replace("{target_host}", docker_lab.container_to_host(container))}
        # Here, `container` only means "which host to mention in the js", not
        # "which container to run this mongosh command in" — those are two
        # different things: commands like rs.remove()/rs.reconfig() must be
        # run against the Primary (or any still-reachable node), never against
        # the target member itself that's about to be removed/possibly
        # already down (that container may well be unreachable). So the exec
        # target is explicitly set to the "primary" sentinel, letting
        # lab_engine._resolve_container() dynamically resolve it to the
        # current Primary.
        params = {**params, "container": "primary"}

    lab_shim = {"docker_backend": incident.get("docker_backend", "replica-set")}
    step_shim = {"action": action}
    return _perform_action(lab_shim, step_shim, params)


def start_incident(incident_id: str) -> dict:
    incident = get_incident(incident_id)
    if incident is None:
        return {"error": f"Unknown incident: {incident_id}"}

    existing = get_active_attempt(incident_id)
    if existing:
        return {"attempt": existing, "incident": public_incident(incident)}

    timeline: list[dict] = []
    setup_ok = True
    for i, setup_action in enumerate(incident.get("initial_state", {}).get("setup", [])):
        try:
            result = _run_incident_action(incident, {"action": setup_action}, {})
        except (docker_lab.DockerUnavailableError, security_lab_docker.DockerUnavailableError) as e:
            result = {"ok": False, "error": str(e)}
        if not (result or {}).get("ok", True):
            setup_ok = False
        timeline.append(
            {
                "type": "setup",
                "id": f"setup-{i}",
                "label": "Environment setup",
                "timestamp": _now(),
                "result": result,
            }
        )

    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO incident_attempts (incident_id, status, timeline_json) VALUES (?, 'in_progress', ?)",
            (incident_id, json.dumps(timeline)),
        )
        conn.commit()
        attempt_id = cur.lastrowid
    finally:
        conn.close()

    attempt = get_active_attempt(incident_id)
    return {"attempt": attempt, "incident": public_incident(incident), "setup_ok": setup_ok}


def public_incident(incident: dict) -> dict:
    """The frontend-facing version — keeps the observation/action catalog
    itself (the user needs it to act), but strips out "answer" fields like
    debrief/correct_action_ids/risky_action_ids to avoid spoilers."""
    return {
        "incident_id": incident["incident_id"],
        "title": incident["title"],
        "domain": incident["domain"],
        "difficulty": incident["difficulty"],
        "requires_docker": incident.get("requires_docker", False),
        "docker_backend": incident.get("docker_backend", "replica-set"),
        "scenario": incident["scenario"],
        "symptoms": incident["symptoms"],
        "objectives": incident["objectives"],
        "observations": [
            {"observation_id": o["observation_id"], "label": o["label"], "requires_target": o.get("requires_target", False)}
            for o in incident.get("observations", [])
        ],
        "available_actions": [
            {
                "action_id": a["action_id"],
                "label": a["label"],
                "risk": a.get("risk", "safe"),
                "requires_target": a.get("requires_target", False),
            }
            for a in incident.get("available_actions", [])
        ],
        "hints": incident.get("hints", []),
    }


def observe(incident_id: str, observation_id: str, params: dict | None = None) -> dict:
    return _run_entry(incident_id, "observe", observation_id, "observation_id", "observations", params)


def act(incident_id: str, action_id: str, params: dict | None = None) -> dict:
    return _run_entry(incident_id, "action", action_id, "action_id", "available_actions", params)


def _run_entry(incident_id: str, entry_type: str, entry_id: str, id_key: str, catalog_key: str, params: dict | None) -> dict:
    params = dict(params or {})
    incident = get_incident(incident_id)
    if incident is None:
        return {"error": f"Unknown incident: {incident_id}"}

    attempt = get_active_attempt(incident_id)
    if attempt is None:
        return {"error": "No incident in progress — start the incident first."}

    entry_def = _find_entry(incident.get(catalog_key, []), entry_id, id_key)
    if entry_def is None:
        return {"error": f"Unknown {id_key}: {entry_id}"}

    try:
        result = _run_incident_action(incident, entry_def, params)
    except (docker_lab.DockerUnavailableError, security_lab_docker.DockerUnavailableError) as e:
        result = {"ok": False, "error": str(e)}

    timeline = attempt["timeline"]
    timeline_entry = {
        "type": entry_type,
        "id": entry_id,
        "label": entry_def["label"],
        "timestamp": _now(),
        "result": result,
    }
    if entry_type == "action":
        timeline_entry["risk"] = entry_def.get("risk", "safe")
    timeline.append(timeline_entry)
    _save_timeline(attempt["id"], timeline)

    success_conditions_met = _check_success_conditions(incident)

    return {
        "entry": timeline_entry,
        "success_conditions_met": success_conditions_met,
    }


def _check_success_conditions(incident: dict) -> bool:
    conditions = incident.get("success_conditions")
    if not conditions:
        return False
    ctype = conditions["type"]
    if ctype == "status_check":
        status = docker_lab.get_status() if incident.get("docker_backend", "replica-set") == "replica-set" else {"docker_available": False, "members": []}
        passed, _ = _check_status(conditions["check"], status, {})
        return passed
    if ctype == "config_check":
        config = docker_lab.get_config()
        passed, _ = _check_config(conditions["check"], config)
        return passed
    if ctype == "command_check":
        action = conditions.get("action")
        if action is None:
            return False
        result = _run_incident_action(incident, {"action": action}, {})
        passed, _ = _check_command(result, conditions)
        return passed
    return False


def resolve_incident(incident_id: str) -> dict:
    """End this attempt: verify success_conditions one final time (this itself
    is part of the basis for the "did they verify their own fix" scoring
    criterion), compute the Practical DBA Evaluation, write it back to
    `incident_attempts`, and return the full Post-Incident Review."""
    incident = get_incident(incident_id)
    if incident is None:
        return {"error": f"Unknown incident: {incident_id}"}

    attempt = get_active_attempt(incident_id)
    if attempt is None:
        return {"error": "No incident in progress — nothing to resolve."}

    success_conditions_met = _check_success_conditions(incident)
    evaluation = incident_evaluation.evaluate_timeline(incident, attempt["timeline"], success_conditions_met)

    conn = get_connection()
    try:
        conn.execute(
            "UPDATE incident_attempts SET status = 'resolved', finished_at = ?, evaluation_json = ? WHERE id = ?",
            (_now(), json.dumps(evaluation), attempt["id"]),
        )
        conn.commit()
    finally:
        conn.close()

    final_attempt = get_latest_attempt(incident_id)
    return {
        "attempt": final_attempt,
        "debrief": incident.get("debrief", {}),
    }


def abandon_incident(incident_id: str) -> dict:
    attempt = get_active_attempt(incident_id)
    if attempt is None:
        return {"error": "No incident in progress — nothing to abandon."}
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE incident_attempts SET status = 'abandoned', finished_at = ? WHERE id = ?",
            (_now(), attempt["id"]),
        )
        conn.commit()
    finally:
        conn.close()
    return get_latest_attempt(incident_id)
