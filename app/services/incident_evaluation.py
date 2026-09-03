"""M18C Practical DBA Evaluation：根據一次 Incident 嘗試的操作時間軸評分。

刻意跟 `app/services/readiness.py`（Certification Readiness）完全分開、不
共用任何計算邏輯——這裡評的是「這一次事故處理得好不好」（診斷順序、有沒有
先蒐證再動手、動手動對了沒、有沒有做不必要/有風險的操作、修復後有沒有驗證、
最後有沒有真的恢復），不是考試分數或及格率。**明確不宣稱這是 MongoDB
官方的 DBA 能力評分**——只是這個訓練工具自己的內部評估，供使用者看
Post-Incident Review 用。
"""

from __future__ import annotations

DISCLAIMER = (
    "This is an internal Practical DBA evaluation for this trainer — "
    "it is not an official MongoDB certification score or assessment."
)


def evaluate_timeline(incident: dict, timeline: list[dict], success_conditions_met: bool) -> dict:
    observe_indices = [i for i, e in enumerate(timeline) if e["type"] == "observe"]
    action_indices = [i for i, e in enumerate(timeline) if e["type"] == "action"]
    actions_taken_ids = {timeline[i]["id"] for i in action_indices}

    criteria = []

    # 1. Diagnosis：第一個 action 之前，有沒有先做過至少一次 observation？
    first_action_index = action_indices[0] if action_indices else None
    diagnosed_first = first_action_index is None or any(i < first_action_index for i in observe_indices)
    criteria.append(
        {
            "criterion": "Diagnosis",
            "passed": diagnosed_first,
            "detail": (
                "You gathered evidence before taking any action."
                if diagnosed_first
                else "You took an action before observing anything — diagnose first, then act."
            ),
        }
    )

    # 2. Evidence Gathering：至少跑過 incident 要求的最小 observation 數量。
    min_observations = incident.get("min_observations_before_action", 1)
    enough_evidence = len(observe_indices) >= min_observations
    criteria.append(
        {
            "criterion": "Evidence Gathering",
            "passed": enough_evidence,
            "detail": f"You ran {len(observe_indices)} observation(s) (recommended at least {min_observations}).",
        }
    )

    # 3. Correct Action：有沒有至少做過一個 incident 標記為「正解」的 action？
    correct_action_ids = set(incident.get("correct_action_ids", []))
    correct_action_taken = bool(correct_action_ids & actions_taken_ids) if correct_action_ids else True
    criteria.append(
        {
            "criterion": "Correct Action",
            "passed": correct_action_taken,
            "detail": (
                "You took the action this incident is designed around."
                if correct_action_taken
                else "You didn't take the action this incident is designed around — see the debrief for what was expected."
            ),
        }
    )

    # 4. Avoided Unnecessary Risk：有沒有做過 incident 標記為 risky 的 action？
    risky_action_ids = set(incident.get("risky_action_ids", []))
    risky_taken = sorted(actions_taken_ids & risky_action_ids)
    criteria.append(
        {
            "criterion": "Avoided Unnecessary Risk",
            "passed": len(risky_taken) == 0,
            "detail": (
                "No unnecessary or risky actions were taken."
                if not risky_taken
                else f"Unnecessary/risky action(s) taken: {', '.join(risky_taken)} — see the debrief for why."
            ),
        }
    )

    # 5. Verification：最後一個 action 之後，有沒有再 observe 過一次確認結果？
    last_action_index = action_indices[-1] if action_indices else None
    verified_after = last_action_index is None or any(i > last_action_index for i in observe_indices)
    criteria.append(
        {
            "criterion": "Verification",
            "passed": verified_after,
            "detail": (
                "You checked the system's state after acting."
                if verified_after
                else "You didn't observe the system again after your last action — always verify a fix worked."
            ),
        }
    )

    # 6. Recovery：最終 success_conditions 有沒有真的達成。
    criteria.append(
        {
            "criterion": "Recovery",
            "passed": success_conditions_met,
            "detail": (
                "The incident's success conditions were met — the system recovered."
                if success_conditions_met
                else "The incident's success conditions were not met by the end of this attempt."
            ),
        }
    )

    passed_count = sum(1 for c in criteria if c["passed"])
    return {
        "disclaimer": DISCLAIMER,
        "criteria": criteria,
        "score": f"{passed_count}/{len(criteria)}",
        "resolved": success_conditions_met,
    }
