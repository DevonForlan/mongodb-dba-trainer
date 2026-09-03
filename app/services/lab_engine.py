"""M16B Practical Lab Framework：讀取 `labs/*.json` 定義的 Lab、執行每個 step
的 action（如果有）、跑 validation、把整體 Lab 進度記到 `lab_progress` 表。

跟 Command Trainer（`app/services/command_trainer.py`）與既有 Certification
Question Bank 完全分開——這裡只用得到 M16 新增的 `lab_progress` 表，不會讀寫
`questions`/`topics`/`quiz_sessions`/`mistake_book`，也不會被 weakness/dashboard
的統計邏輯讀到。

Step 內部的完成狀態（哪些 step 已經跑過、跑的結果）刻意不存進 SQLite——那只是
「使用者正在這次操作中處理到第幾步」的暫時 UI 狀態，交給前端自己記在頁面
變數裡就夠了（例如 step 4 記下的 previous_primary，傳給 step 6 驗證用）。
資料庫只記錄「這個 Lab 整體有沒有開始/完成過幾次」這種真正需要跨 session
保留的進度，避免為了完成追蹤過度設計 schema。

每個 Lab 用 `docker_backend` 欄位（預設 `"replica-set"`）指定要對著哪個 Docker
環境操作——M16C/M17A/M17C 共用 `docker_lab.py` 控制的 3-node replica set；M17B
Security Lab 則指定 `"security"`，對著完全獨立、從一開始就用 `--auth` 啟動的
`security_lab_docker.py` 環境操作（兩個 Docker 環境彼此隔離，理由見
`security_lab_docker.py` 的模組說明）。

`action` 欄位依 `docker_backend` 有不同形式：
- `"replica-set"`：字串（例如 "step_down_primary"/"stop_node"/"start_node"）
  直接對應 `docker_lab.py` 裡同名的 M16C 專用函式；物件
  `{"kind": "mongosh"|"tool", ...}` 是給 M17A/M17C 用的通用命令執行原語，
  `container` 欄位可以省略或寫 `"primary"`，執行當下動態解析目前的 Primary。
- `"security"`：物件 `{"kind": "mongosh_root"|"mongosh_user", ...}`，分別對應
  `security_lab_docker.py` 的 `run_mongosh_as_root`/`run_mongosh_as_user`。

`validation.type` 有四種：`status_check`/`config_check`（純讀，不需要 action）、
`docker_action`（驗證就是看 action 本身有沒有成功）、`command_check`（驗證 action
執行後的文字輸出，`check` 可以是 `success_contains` 或 `failure_contains`——後者
專門給「刻意示範認證/授權失敗」這種步驟用，失敗本身就是預期結果）、以及
`manual_confirm`（沒有可自動驗證的狀態，純引導式/概念性步驟，使用者讀過即完成）。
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
# lab_progress：只記錄「整個 Lab」層級的狀態，不記錄個別 step。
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
    """只刪除這個 Lab 在 `lab_progress` 的進度紀錄，跟 Docker lab 本身的
    reset（`docker_lab.reset_lab()`）是兩件事——這裡純粹是把「完成度」歸零，
    不會動到 Docker container/volume。"""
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
# Step 執行與驗證
# ---------------------------------------------------------------------------

def _resolve_container(params: dict, action: dict) -> str | None:
    """M17A/M17C 的 action 通常不寫死 container——mongodump/mongorestore/寫入
    操作都要對著「目前的」Primary 下，而 M16C 的 step-down 練習可能已經讓
    Primary 換過人。省略 container，或明確寫 "primary"，都會在執行當下動態解析。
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
    """`check` 有兩種：
    - `success_contains`（預設）：指令要成功執行，且輸出（stdout+stderr）包含
      `expect` 指定的文字。大多數 Lab 步驟用這種。
    - `failure_contains`：指令要「失敗」，且失敗訊息包含 `expect` 指定的文字——
      給 M17B 的 Authentication/Authorization Failure 這種「刻意示範錯誤」的
      步驟用，失敗本身就是預期的教學結果，不是這個檢查的錯誤。
    兩種都合併看 stdout+stderr，因為 mongodump/mongorestore 這類 CLI 工具習慣把
    進度/錯誤訊息印到 stderr，不是 stdout。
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
        # 執行 step-down 之前先記下目前的 Primary，讓 confirm-new-primary 這一步
        # 可以驗證「新 Primary 跟 step-down 之前不一樣」。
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
        # 引導式/概念性的步驟——沒有可以自動驗證的實際狀態（例如純粹是說明文字），
        # 使用者讀過、按下「Run This Step」即視為完成。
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
