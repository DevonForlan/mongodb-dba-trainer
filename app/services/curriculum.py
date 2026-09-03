"""Curriculum 結構的載入、驗證、與 Certification Objective Coverage 計算（M10）。

純資料/函式層級，不碰 SQLite——Coverage 只需要回答「這個 objective_id 有沒有題目
對應到」，而 curriculum/question_objective_map.json（M9 產出）已經直接記錄了
question_code → objective_id 的對應，不需要透過 topics 表的 topic_id 反查。

三個 JSON 來源檔的定位：
- curriculum/topics.json：Domain → Topic 的專案內部結構（哪些 Topic 存在、屬於哪個
  Domain），也記錄每個 Topic 對應到哪些官方 objective_id（供第二點的一致性驗證）。
- curriculum/certification_objectives.json：M9 建立的官方 Objective Ground Truth。
- curriculum/question_objective_map.json：現有題目到 objective_id 的對應（M9 產出，
  UNMAPPED 題目的 mapped_objective_id 為 None）。
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
QUESTIONS_DIR = ROOT / "questions"

VALID_RELEVANCE = {"exam_objective", "official_learning_path", "supporting_documentation", "NEEDS_VERIFICATION"}
RELEVANCE_RANK = {
    "NEEDS_VERIFICATION": 1,
    "supporting_documentation": 2,
    "official_learning_path": 3,
    "exam_objective": 4,
}


def load_topics() -> list[dict]:
    """回傳 topics.json 的原始巢狀結構（Domain → Topic）。"""
    return json.loads((CURRICULUM_DIR / "topics.json").read_text(encoding="utf-8"))


def load_objectives() -> list[dict]:
    return json.loads((CURRICULUM_DIR / "certification_objectives.json").read_text(encoding="utf-8"))


def load_question_map() -> list[dict]:
    return json.loads((CURRICULUM_DIR / "question_objective_map.json").read_text(encoding="utf-8"))


def load_all_questions() -> dict[str, dict]:
    """讀取 `questions/*.json`（不含 `questions/variants/` 子目錄），回傳
    `{question_id: 完整題目物件}`。給需要讀取 M11 provenance 欄位
    （`objective_id`/`source_type`/`source_refs`/`verification_status`）的呼叫端用
    （例如 M13 AI Tutor 的 grounding context），這些欄位只存在 JSON 來源檔，
    沒有寫進 SQLite（見 docs/data-model.md）。
    """
    questions: dict[str, dict] = {}
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        for q in json.loads(path.read_text(encoding="utf-8")):
            questions[q["question_id"]] = q
    return questions


def flatten_topics(domains: list[dict] | None = None) -> list[dict]:
    """把 Domain → Topic 巢狀結構攤平成一列一個 topic，補上 domain_id/domain/category。"""
    if domains is None:
        domains = load_topics()
    flat = []
    for domain in domains:
        for topic in domain["topics"]:
            flat.append(
                {
                    **topic,
                    "domain_id": domain["domain_id"],
                    "domain": domain["domain"],
                    "category": domain["category"],
                }
            )
    return flat


def validate_curriculum(
    domains: list[dict] | None = None,
    objectives: list[dict] | None = None,
    question_map: list[dict] | None = None,
) -> list[str]:
    """回傳所有結構性問題的清單（空清單代表通過）。純函式，方便 pytest 逐條檢查。"""
    domains = domains if domains is not None else load_topics()
    objectives = objectives if objectives is not None else load_objectives()
    question_map = question_map if question_map is not None else load_question_map()

    errors: list[str] = []
    topics = flatten_topics(domains)
    valid_objective_ids = {o["objective_id"] for o in objectives}

    domain_ids = [d["domain_id"] for d in domains]
    dup_domain_ids = {d for d in domain_ids if domain_ids.count(d) > 1}
    if dup_domain_ids:
        errors.append(f"duplicate domain_id: {dup_domain_ids}")

    topic_ids = [t["topic_id"] for t in topics]
    dup_topic_ids = {t for t in topic_ids if topic_ids.count(t) > 1}
    if dup_topic_ids:
        errors.append(f"duplicate topic_id: {dup_topic_ids}")

    for t in topics:
        for oid in t.get("objective_ids", []):
            if oid not in valid_objective_ids:
                errors.append(f"topic {t['topic_id']} references dangling objective_id {oid}")
        relevance = t.get("certification_relevance")
        if relevance not in VALID_RELEVANCE:
            errors.append(f"topic {t['topic_id']} has illegal certification_relevance: {relevance}")

    for entry in question_map:
        oid = entry.get("mapped_objective_id")
        if oid is not None and oid not in valid_objective_ids:
            errors.append(f"question {entry['question_code']} maps to dangling objective_id {oid}")

    return errors


def rollup_relevance(objective_ids: list[str], objectives: list[dict] | None = None) -> str | None:
    """topic 底下多個 objective 的 certification_relevance 取「信心等級最高」的一個。"""
    objectives = objectives if objectives is not None else load_objectives()
    by_id = {o["objective_id"]: o["certification_relevance"] for o in objectives}
    relevances = [by_id[oid] for oid in objective_ids if oid in by_id]
    if not relevances:
        return None
    return max(relevances, key=lambda r: RELEVANCE_RANK.get(r, 0))


def compute_domain_coverage(
    objectives: list[dict] | None = None,
    question_map: list[dict] | None = None,
) -> list[dict]:
    """依 certification_objectives.json 的 domain 分組，算每個 Domain 的 objective coverage。

    「covered」定義：question_objective_map.json 裡至少有一題的 mapped_objective_id
    等於這個 objective_id（UNMAPPED 題目的 mapped_objective_id 是 None，不計入）。
    """
    objectives = objectives if objectives is not None else load_objectives()
    question_map = question_map if question_map is not None else load_question_map()

    covered_ids = {e["mapped_objective_id"] for e in question_map if e.get("mapped_objective_id")}

    by_domain: dict[str, dict] = {}
    for obj in objectives:
        entry = by_domain.setdefault(obj["domain"], {"domain": obj["domain"], "objective_ids": []})
        entry["objective_ids"].append(obj["objective_id"])

    results = []
    for domain, entry in by_domain.items():
        objective_ids = entry["objective_ids"]
        covered = [oid for oid in objective_ids if oid in covered_ids]
        uncovered = [oid for oid in objective_ids if oid not in covered_ids]
        results.append(
            {
                "domain": domain,
                "objective_count": len(objective_ids),
                "covered_count": len(covered),
                "uncovered_count": len(uncovered),
                "uncovered_objective_ids": sorted(uncovered),
            }
        )
    return sorted(results, key=lambda r: r["domain"])


def compute_overall_coverage(
    objectives: list[dict] | None = None,
    question_map: list[dict] | None = None,
) -> dict:
    """總覽版本：總 objective 數、covered 數、coverage 百分比。"""
    objectives = objectives if objectives is not None else load_objectives()
    question_map = question_map if question_map is not None else load_question_map()

    covered_ids = {e["mapped_objective_id"] for e in question_map if e.get("mapped_objective_id")}
    total = len(objectives)
    covered = sum(1 for o in objectives if o["objective_id"] in covered_ids)
    return {
        "total_objectives": total,
        "covered_objectives": covered,
        "coverage_percent": round(100.0 * covered / total, 1) if total else 0.0,
    }
