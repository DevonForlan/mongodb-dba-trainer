"""Loading and validation of the curriculum structure, and Certification
Objective Coverage calculation (M10).

Pure data/function level — this never touches SQLite. Coverage only needs to
answer "does this objective_id have any question mapped to it", and
curriculum/question_objective_map.json (produced by M9) already records the
question_code -> objective_id mapping directly, so there's no need to go
through the topics table's topic_id to look it up.

What the three source JSON files are for:
- curriculum/topics.json: the project's internal Domain -> Topic structure
  (which Topics exist, which Domain each belongs to), and also records which
  official objective_id(s) each Topic maps to (used for the consistency check
  described below).
- curriculum/certification_objectives.json: the official Objective Ground
  Truth established by M9.
- curriculum/question_objective_map.json: the mapping of existing questions to
  objective_id (produced by M9; an UNMAPPED question's mapped_objective_id is None).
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
    """Return topics.json's raw nested structure (Domain -> Topic)."""
    return json.loads((CURRICULUM_DIR / "topics.json").read_text(encoding="utf-8"))


def load_objectives() -> list[dict]:
    return json.loads((CURRICULUM_DIR / "certification_objectives.json").read_text(encoding="utf-8"))


def load_question_map() -> list[dict]:
    return json.loads((CURRICULUM_DIR / "question_objective_map.json").read_text(encoding="utf-8"))


def load_all_questions() -> dict[str, dict]:
    """Read `questions/*.json` (excluding the `questions/variants/` subdirectory)
    and return `{question_id: full question object}`. For callers that need the
    M11 provenance fields (`objective_id`/`source_type`/`source_refs`/
    `verification_status`) — e.g. the M13 AI Tutor's grounding context — since
    these fields only exist in the JSON source files and were never written
    into SQLite (see docs/data-model.md).
    """
    questions: dict[str, dict] = {}
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        for q in json.loads(path.read_text(encoding="utf-8")):
            questions[q["question_id"]] = q
    return questions


def flatten_topics(domains: list[dict] | None = None) -> list[dict]:
    """Flatten the Domain -> Topic nested structure into one row per topic, filling in domain_id/domain/category."""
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
    """Return a list of all structural issues found (an empty list means it passed). A pure function, so pytest can check each item individually."""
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
    """Among the multiple objectives under a topic, take the certification_relevance with the "highest confidence level"."""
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
    """Group by domain as defined in certification_objectives.json, and compute each Domain's objective coverage.

    Definition of "covered": at least one entry in question_objective_map.json
    has a mapped_objective_id equal to this objective_id (an UNMAPPED
    question's mapped_objective_id is None, so it doesn't count).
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
    """Overview version: total objective count, covered count, coverage percentage."""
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
