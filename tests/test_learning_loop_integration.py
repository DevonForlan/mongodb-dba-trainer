"""M19E End-to-End Learning Loop: verifies that the closed loop "Dashboard →
Recommended Action → Practice/Command/Lab/Incident → Result → Progress updated →
Dashboard/Readiness recalculated → New recommendation" actually holds — rather
than assuming integration works just because each individual system has its own
tests, this runs straight through the sequence once and asserts that every step
is actually reflected in the next.
"""

from app.db.connection import get_connection
from app.routers.command_trainer import answer as command_trainer_answer, AnswerRequest as CommandAnswerRequest
from app.routers.dashboard import get_dashboard_summary
from app.routers.incidents import act, observe, resolve_incident, start_incident, EntryRequest
from app.services import command_trainer, docker_lab, incident_engine, lab_engine, practical_readiness


def test_full_loop_from_empty_to_activity_updates_dashboard_and_recommendations(temp_db, monkeypatch):
    # 1. Dashboard starting point: an empty database should show Insufficient
    #    Evidence, and the first recommendation should not be "everything's
    #    strong, go take the Mock Exam".
    baseline = get_dashboard_summary()
    assert baseline["practical_readiness"]["level"] == "Insufficient Evidence"
    baseline_evidence = baseline["practical_readiness"]["evidence"]["total_evidence_points"]
    assert baseline_evidence == 0
    baseline_recs = {r["action"] for r in baseline["recommendations"]}
    assert "Mock Exam" not in baseline_recs

    # 2. Follow the Recommended Next Action and do the Command Trainer (the
    #    recommendation engine is guaranteed right now to suggest Command Fluency
    #    related items, since there is no data at all yet).
    assert any(r["action"] == "Command Trainer" for r in baseline["recommendations"])
    scenario = command_trainer.load_scenarios()[0]
    for _ in range(10):
        command_trainer_answer(CommandAnswerRequest(scenario_id=scenario["scenario_id"], selected=scenario["correct_answer"]))

    # 3. Progress updated: the Command Trainer stats should reflect the answers just submitted.
    after_command = get_dashboard_summary()
    assert after_command["command_trainer"]["total"] == 10
    assert after_command["practical_readiness"]["evidence"]["total_evidence_points"] == 10

    # 4. Complete a Lab (simulating a user following another recommendation to do Practical Labs).
    lab_engine.mark_complete("replica-set-lab")
    lab_engine.mark_complete("backup-restore-lab")
    lab_engine.mark_complete("security-lab")
    lab_engine.mark_complete("performance-lab")

    after_labs = get_dashboard_summary()
    assert all(l["status"] == "completed" for l in after_labs["labs"])
    labs_dim = next(d for d in after_labs["practical_readiness"]["dimensions"] if d["name"] == "Practical Lab Completion")
    assert labs_dim["score"] == 100.0
    # This dimension is now maxed out, so it should no longer be listed as an evidence gap.
    assert "Practical Lab Completion" not in after_labs["practical_readiness"]["evidence_gaps"]

    # 5. Resolve an Incident (simulating a user following an Incident Diagnosis related recommendation).
    monkeypatch.setattr(docker_lab, "get_secondary_container", lambda: "dba-trainer-mongodb2")
    monkeypatch.setattr(docker_lab, "stop_node", lambda container: {"ok": True, "stdout": "", "stderr": ""})
    monkeypatch.setattr(docker_lab, "run_mongosh", lambda container, js, timeout=20.0: {"ok": True, "stdout": "[]", "stderr": ""})
    monkeypatch.setattr(
        docker_lab, "get_status",
        lambda: {"docker_available": True, "primary": "mongodb1:27017", "healthy": True, "members": []},
    )

    start_incident("replset-member-down")
    observe("replset-member-down", "check-status", EntryRequest(params={}))
    act("replset-member-down", "restart-member", EntryRequest(params={"container": "dba-trainer-mongodb2"}))
    observe("replset-member-down", "check-status", EntryRequest(params={}))
    resolve_result = resolve_incident("replset-member-down")
    assert resolve_result["attempt"]["evaluation"]["resolved"] is True

    # 6. Dashboard / Readiness recalculated: overall evidence should have
    #    accumulated across the three sources (command trainer 10 + lab
    #    attempt_count + incident 1), and the Incident related dimension should
    #    have gone from "no evidence" to having a score.
    final = get_dashboard_summary()
    final_evidence = final["practical_readiness"]["evidence"]
    assert final_evidence["total_evidence_points"] > baseline_evidence
    assert final_evidence["command_trainer_attempts"] == 10
    assert final_evidence["incident_attempts"] == 1

    diagnosis_dim = next(d for d in final["practical_readiness"]["dimensions"] if d["name"] == "Incident Diagnosis")
    assert diagnosis_dim["confidence"] > 0.0
    assert diagnosis_dim["score"] > 0.0

    # 7. New recommendation: Command Trainer is no longer needed (already
    #    sufficiently practiced), and Practical Labs are no longer needed (4/4
    #    complete) — the recommendation engine should reflect this change, not
    #    just return the exact same recommendation every time.
    final_recs = {r["action"] for r in final["recommendations"]}
    assert final_recs != baseline_recs


def test_practical_readiness_endpoint_matches_dashboard_embedded_copy(temp_db):
    """The standalone `/api/practical-readiness` endpoint must compute the same
    result as the copy embedded in the dashboard — not two separately maintained
    pieces of logic."""
    from app.routers.practical_readiness import get_practical_readiness

    standalone = get_practical_readiness()
    embedded = get_dashboard_summary()["practical_readiness"]

    assert standalone["level"] == embedded["level"]
    assert standalone["score"] == embedded["score"]
    assert [d["name"] for d in standalone["dimensions"]] == [d["name"] for d in embedded["dimensions"]]
