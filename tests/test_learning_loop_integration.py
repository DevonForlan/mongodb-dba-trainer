"""M19E End-to-End Learning Loop：驗證「Dashboard → Recommended Action →
Practice/Command/Lab/Incident → Result → Progress updated → Dashboard/Readiness
recalculated → New recommendation」這個閉環真的成立——不是個別系統各自有測試
就假設整合沒問題，這裡直接照順序跑過一輪，斷言每一步都確實反映到下一步。
"""

from app.db.connection import get_connection
from app.routers.command_trainer import answer as command_trainer_answer, AnswerRequest as CommandAnswerRequest
from app.routers.dashboard import get_dashboard_summary
from app.routers.incidents import act, observe, resolve_incident, start_incident, EntryRequest
from app.services import command_trainer, docker_lab, incident_engine, lab_engine, practical_readiness


def test_full_loop_from_empty_to_activity_updates_dashboard_and_recommendations(temp_db, monkeypatch):
    # 1. Dashboard 起點：空資料庫，應該是 Insufficient Evidence，且第一個建議
    #    不應該是「一切都很強，去考 Mock Exam」。
    baseline = get_dashboard_summary()
    assert baseline["practical_readiness"]["level"] == "Insufficient Evidence"
    baseline_evidence = baseline["practical_readiness"]["evidence"]["total_evidence_points"]
    assert baseline_evidence == 0
    baseline_recs = {r["action"] for r in baseline["recommendations"]}
    assert "Mock Exam" not in baseline_recs

    # 2. 依照 Recommended Next Action 去做 Command Trainer（推薦引擎目前一定會建議
    #    Command Fluency 相關項目，因為完全沒有資料）。
    assert any(r["action"] == "Command Trainer" for r in baseline["recommendations"])
    scenario = command_trainer.load_scenarios()[0]
    for _ in range(10):
        command_trainer_answer(CommandAnswerRequest(scenario_id=scenario["scenario_id"], selected=scenario["correct_answer"]))

    # 3. Progress updated：Command Trainer 的統計應該反映剛剛的作答。
    after_command = get_dashboard_summary()
    assert after_command["command_trainer"]["total"] == 10
    assert after_command["practical_readiness"]["evidence"]["total_evidence_points"] == 10

    # 4. 完成一個 Lab（模擬使用者依照另一項推薦去做 Practical Labs）。
    lab_engine.mark_complete("replica-set-lab")
    lab_engine.mark_complete("backup-restore-lab")
    lab_engine.mark_complete("security-lab")
    lab_engine.mark_complete("performance-lab")

    after_labs = get_dashboard_summary()
    assert all(l["status"] == "completed" for l in after_labs["labs"])
    labs_dim = next(d for d in after_labs["practical_readiness"]["dimensions"] if d["name"] == "Practical Lab Completion")
    assert labs_dim["score"] == 100.0
    # 這個維度做滿了，不應該再被列為 evidence gap。
    assert "Practical Lab Completion" not in after_labs["practical_readiness"]["evidence_gaps"]

    # 5. 解決一個 Incident（模擬使用者依照 Incident Diagnosis 相關推薦去做）。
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

    # 6. Dashboard / Readiness recalculated：整體 evidence 應該累加了三個來源
    #    （command trainer 10 + lab attempt_count + incident 1），且 Incident 相關
    #    維度應該從「沒有證據」變成有分數。
    final = get_dashboard_summary()
    final_evidence = final["practical_readiness"]["evidence"]
    assert final_evidence["total_evidence_points"] > baseline_evidence
    assert final_evidence["command_trainer_attempts"] == 10
    assert final_evidence["incident_attempts"] == 1

    diagnosis_dim = next(d for d in final["practical_readiness"]["dimensions"] if d["name"] == "Incident Diagnosis")
    assert diagnosis_dim["confidence"] > 0.0
    assert diagnosis_dim["score"] > 0.0

    # 7. New recommendation：不再需要 Command Trainer（已經有足夠攻讀），也不再
    #    需要 Practical Labs（4/4 完成）——推薦引擎應該反映出這個變化，不是
    #    每次都回傳一模一樣的建議。
    final_recs = {r["action"] for r in final["recommendations"]}
    assert final_recs != baseline_recs


def test_practical_readiness_endpoint_matches_dashboard_embedded_copy(temp_db):
    """`/api/practical-readiness` 獨立端點跟 dashboard 內嵌的那份要算出同樣的
    結果——不是兩套各自維護的邏輯。"""
    from app.routers.practical_readiness import get_practical_readiness

    standalone = get_practical_readiness()
    embedded = get_dashboard_summary()["practical_readiness"]

    assert standalone["level"] == embedded["level"]
    assert standalone["score"] == embedded["score"]
    assert [d["name"] for d in standalone["dimensions"]] == [d["name"] for d in embedded["dimensions"]]
