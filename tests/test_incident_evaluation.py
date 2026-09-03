"""M18C Practical DBA Evaluation：純函式測試，不需要 DB 或 Docker。"""

from app.services.incident_evaluation import DISCLAIMER, evaluate_timeline

INCIDENT = {
    "min_observations_before_action": 1,
    "correct_action_ids": ["restart-member"],
    "risky_action_ids": ["reconfig-remove-member"],
}


def _entry(entry_type, entry_id, **extra):
    return {"type": entry_type, "id": entry_id, "label": entry_id, "timestamp": "2026-01-01 00:00:00", **extra}


def test_disclaimer_present_and_not_claiming_official_score():
    result = evaluate_timeline(INCIDENT, [], False)
    assert result["disclaimer"] == DISCLAIMER
    assert "not an official" in DISCLAIMER.lower()


def test_ideal_timeline_passes_every_criterion():
    timeline = [
        _entry("observe", "check-status"),
        _entry("observe", "check-config"),
        _entry("action", "restart-member", risk="safe"),
        _entry("observe", "check-status"),
    ]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=True)
    assert all(c["passed"] for c in result["criteria"])
    assert result["score"] == "6/6"
    assert result["resolved"] is True


def test_acting_before_observing_fails_diagnosis():
    timeline = [_entry("action", "restart-member", risk="safe")]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=True)
    diagnosis = next(c for c in result["criteria"] if c["criterion"] == "Diagnosis")
    assert diagnosis["passed"] is False


def test_no_observation_before_action_fails_evidence_gathering():
    timeline = [_entry("action", "restart-member", risk="safe")]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=False)
    evidence = next(c for c in result["criteria"] if c["criterion"] == "Evidence Gathering")
    assert evidence["passed"] is False


def test_taking_only_wrong_action_fails_correct_action():
    timeline = [
        _entry("observe", "check-status"),
        _entry("action", "reconfig-remove-member", risk="risky"),
    ]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=False)
    correct = next(c for c in result["criteria"] if c["criterion"] == "Correct Action")
    assert correct["passed"] is False


def test_taking_risky_action_fails_avoided_risk_even_if_also_correct():
    timeline = [
        _entry("observe", "check-status"),
        _entry("action", "restart-member", risk="safe"),
        _entry("action", "reconfig-remove-member", risk="risky"),
    ]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=True)
    risk = next(c for c in result["criteria"] if c["criterion"] == "Avoided Unnecessary Risk")
    assert risk["passed"] is False
    assert "reconfig-remove-member" in risk["detail"]

    correct = next(c for c in result["criteria"] if c["criterion"] == "Correct Action")
    assert correct["passed"] is True


def test_no_observation_after_last_action_fails_verification():
    timeline = [
        _entry("observe", "check-status"),
        _entry("action", "restart-member", risk="safe"),
    ]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=True)
    verification = next(c for c in result["criteria"] if c["criterion"] == "Verification")
    assert verification["passed"] is False


def test_never_acting_at_all_does_not_crash_and_fails_recovery():
    timeline = [_entry("observe", "check-status")]
    result = evaluate_timeline(INCIDENT, timeline, success_conditions_met=False)
    recovery = next(c for c in result["criteria"] if c["criterion"] == "Recovery")
    assert recovery["passed"] is False
    # 沒有任何 action，Diagnosis/Verification 兩個「相對於 action 位置」的判斷
    # 不應該因為找不到 action 而誤判成失敗——沒有 action 就沒有「先動作」或
    # 「動作後沒驗證」這回事。
    assert next(c for c in result["criteria"] if c["criterion"] == "Diagnosis")["passed"] is True
    assert next(c for c in result["criteria"] if c["criterion"] == "Verification")["passed"] is True


def test_incident_with_no_correct_action_ids_does_not_penalize():
    incident = {**INCIDENT, "correct_action_ids": []}
    timeline = [_entry("observe", "check-status"), _entry("action", "anything", risk="safe")]
    result = evaluate_timeline(incident, timeline, success_conditions_met=True)
    correct = next(c for c in result["criteria"] if c["criterion"] == "Correct Action")
    assert correct["passed"] is True
