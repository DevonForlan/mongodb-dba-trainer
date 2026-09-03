"""M18 Incident Simulator：讀取 `incidents/*.json` 定義的故障情境、啟動時佈署
初始故障狀態、讓使用者自由選擇 observation/action（不是像 Lab Framework 那樣
固定一步一步照做）、記錄完整操作歷程、結束時產生 Post-Incident Review。

刻意重用 `app/services/lab_engine.py` 內部的執行原語（`_perform_action`/
`_check_status`/`_check_config`/`_check_command`），不重新做一套 Docker 執行層——
Incident 的 `action` 欄位跟 Lab 的 `action` 欄位是同一種形狀
（`{"kind": "mongosh"|"tool"|"mongosh_root"|"mongosh_user"}` 或 M16C 的
`"step_down_primary"`/`"stop_node"`/`"start_node"` 字串），`docker_backend`
也是同一套（`"replica-set"` 用 `docker_lab.py`，`"security"` 用
`security_lab_docker.py`）。這裡只是把「固定一步一步」換成「使用者自己選
observation/action、系統記錄下來」的互動模式。

跟 Lab Framework 不同的地方：Incident 是投查式的，同一次嘗試裡使用者做了
哪些 observation/action、順序為何，是 Post-Incident Review 一定要能重現的
資訊，所以完整時間軸存進 `incident_attempts.timeline_json`（每次嘗試各自
一筆），不是像 `lab_progress` 那樣只保留「目前狀態」。評分邏輯（Practical DBA
Evaluation，跟 Certification Readiness 的考試分數模型無關）在
`app/services/incident_evaluation.py`。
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
# incident_attempts：每次嘗試各自一筆，完整時間軸存 JSON。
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
    """清掉這個 incident 的所有嘗試歷史，回到 not_started。不會動到 Docker
    container/volume——底層 Docker 環境的重設仍是既有的
    `/api/docker-lab/reset` / `/api/security-lab-docker/reset`。"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM incident_attempts WHERE incident_id = ?", (incident_id,))
        conn.commit()
    finally:
        conn.close()
    return {"incident_id": incident_id, "status": "not_started"}


# ---------------------------------------------------------------------------
# 啟動 / observe / act / resolve / abandon
# ---------------------------------------------------------------------------

def _configure_secondary_delay(delay_seconds: int = 30) -> dict:
    """Incident 02 的情境佈署專用：動態挑一個 Secondary，把它 reconfig 成
    delayed member（secondaryDelaySecs + priority/votes 歸零，這是 MongoDB
    對 delayed member 的硬性要求）。這是真的 rs.reconfig()，不是假造的延遲，
    Lab Framework 不需要這種「系統自動挑目標」的邏輯，所以放在這裡而不是
    lab_engine.py。"""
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


# Incident 情境佈署（`initial_state.setup`）用的特殊 sentinel——這些是「系統
# 自動挑目標」的動態邏輯，Lab Framework 的固定步驟不需要，所以不塞進
# lab_engine._perform_action()，各自對應一個小函式。
_SETUP_SENTINELS = {
    "stop_a_secondary": lambda: (
        docker_lab.stop_node(docker_lab.get_secondary_container())
        if docker_lab.get_secondary_container()
        else {"ok": False, "error": "No Secondary member found to stop."}
    ),
    "configure_secondary_delay": _configure_secondary_delay,
}


def _run_incident_action(incident: dict, action_def: dict, params: dict) -> dict | None:
    """把 incident 的 `docker_backend` + 一個 observation/action 定義的
    `action` 欄位，包成 lab_engine._perform_action() 認得的形狀直接重用——
    不重新實作一套 Docker 執行邏輯。額外支援兩件 Lab Framework 不需要的事：
    - `initial_state.setup` 裡的動態目標 sentinel（見 `_SETUP_SENTINELS`）。
    - action 的 `js` 裡如果有 `{target_host}` 佔位字串，用 `params["container"]`
      換算成 host:port 字串代入——給「使用者自己選一個目標節點」的 action 用
      （例如 rs.remove('{target_host}')）。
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
        # `container` 在這裡只是「js 裡要提到哪個 host」，不是「要在哪個
        # container 裡執行這段 mongosh」——這兩件事不一樣：rs.remove()/
        # rs.reconfig() 這類指令必須對著 Primary（或任何還連得上的節點）下，
        # 不能對著「正要被移除/可能已經下線的目標成員自己」下（那個 container
        # 很可能根本連不上）。所以把 exec 目標明確改成 "primary" sentinel，
        # 讓 lab_engine._resolve_container() 動態解析成目前的 Primary。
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
    """給前端的版本——保留 observation/action 目錄本身（使用者要用它們來操作），
    但拿掉 debrief/correct_action_ids/risky_action_ids 這些「答案」，避免劇透。"""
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
    """結束這次嘗試：最後再驗證一次 success_conditions（這本身就是「有沒有
    verify 自己的修復」這個評分項目的依據之一），計算 Practical DBA
    Evaluation，寫回 `incident_attempts`，回傳完整的 Post-Incident Review。"""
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
