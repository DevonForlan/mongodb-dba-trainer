"""Structural validation of the M11 Question Bank Expansion.

Covers: question_id uniqueness, objective_id/topic_code validity,
correct_answer format, wrong_answer_explanations completeness, source_refs
honesty (VERIFIED_* must cite a source, PROTOTYPE_ONLY is allowed not to),
every Domain/Objective having question coverage, and consistency with
question_objective_map.json. Purely reads JSON files, never touches the DB.
"""

import json
from collections import Counter
from pathlib import Path

import pytest

from app.services import curriculum

PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_DIR = PROJECT_ROOT / "questions"

VALID_QUESTION_TYPES = {"single", "multiple"}
VALID_DIFFICULTY = {"easy", "medium", "hard"}
VALID_VERIFICATION_STATUS = {
    "VERIFIED_OFFICIAL",
    "VERIFIED_DOCUMENTATION",
    "NEEDS_VERIFICATION",
    "PROTOTYPE_ONLY",
    "INSUFFICIENT_SOURCE_EVIDENCE",
}
REQUIRES_SOURCE_REFS = {"VERIFIED_OFFICIAL", "VERIFIED_DOCUMENTATION"}

REQUIRED_FIELDS = {
    "question_id", "topic_code", "objective_id", "question_type", "question",
    "options", "correct_answer", "explanation", "wrong_answer_explanations",
    "keywords", "difficulty", "source", "source_type", "source_refs", "verification_status",
}


@pytest.fixture(scope="module")
def all_questions():
    qs = []
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        qs.extend(json.loads(path.read_text(encoding="utf-8")))
    return qs


@pytest.fixture(scope="module")
def objectives():
    return curriculum.load_objectives()


@pytest.fixture(scope="module")
def flat_topics():
    return curriculum.flatten_topics()


@pytest.fixture(scope="module")
def question_map():
    return curriculum.load_question_map()


def test_every_question_has_required_fields(all_questions):
    for q in all_questions:
        missing = REQUIRED_FIELDS - q.keys()
        assert not missing, f"{q.get('question_id')} missing fields: {missing}"


def test_question_id_is_unique(all_questions):
    ids = [q["question_id"] for q in all_questions]
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate question_id: {duplicates}"


def test_topic_code_is_valid(all_questions, flat_topics):
    valid_codes = {t["topic_id"] for t in flat_topics}
    for q in all_questions:
        assert q["topic_code"] in valid_codes, (
            f"{q['question_id']} references unknown topic_code {q['topic_code']}"
        )


def test_domain_is_valid_via_topic(all_questions, flat_topics):
    """Every question's topic_code must resolve back to an existing Domain (category)."""
    valid_codes = {t["topic_id"]: t["category"] for t in flat_topics}
    for q in all_questions:
        assert valid_codes[q["topic_code"]], f"{q['question_id']} resolves to an empty domain/category"


def test_objective_id_exists_and_no_dangling_reference(all_questions, objectives):
    valid_ids = {o["objective_id"] for o in objectives}
    for q in all_questions:
        assert q["objective_id"] in valid_ids, (
            f"{q['question_id']} references dangling objective_id {q['objective_id']}"
        )


def test_every_question_has_a_correct_answer(all_questions):
    for q in all_questions:
        assert isinstance(q["correct_answer"], list) and len(q["correct_answer"]) > 0, (
            f"{q['question_id']} has no correct_answer"
        )


def test_correct_answer_indexes_exist_in_options(all_questions):
    for q in all_questions:
        n_opts = len(q["options"])
        for idx in q["correct_answer"]:
            assert 0 <= idx < n_opts, f"{q['question_id']} correct_answer index {idx} out of range"


def test_multiple_choice_format_is_valid(all_questions):
    for q in all_questions:
        if q["question_type"] == "multiple":
            assert len(q["correct_answer"]) >= 2, (
                f"{q['question_id']} is question_type=multiple but has <2 correct answers"
            )
        elif q["question_type"] == "single":
            assert len(q["correct_answer"]) == 1, (
                f"{q['question_id']} is question_type=single but has !=1 correct answers"
            )
        else:
            pytest.fail(f"{q['question_id']} has illegal question_type {q['question_type']}")


def test_wrong_answer_explanations_cover_every_distractor(all_questions):
    """Every option that isn't the correct answer must have an explanation — can't just write the correct one or omit an option."""
    for q in all_questions:
        n_opts = len(q["options"])
        expected_wrong = set(range(n_opts)) - set(q["correct_answer"])
        actual_keys = {int(k) for k in q["wrong_answer_explanations"].keys()}
        assert actual_keys == expected_wrong, (
            f"{q['question_id']} wrong_answer_explanations keys {actual_keys} != expected {expected_wrong}"
        )
        for explanation in q["wrong_answer_explanations"].values():
            assert isinstance(explanation, str) and len(explanation.strip()) > 5, (
                f"{q['question_id']} has a trivial/empty wrong-answer explanation"
            )


def test_explanation_is_not_empty(all_questions):
    for q in all_questions:
        assert q["explanation"] and q["explanation"].strip(), f"{q['question_id']} has empty explanation"


def test_verification_status_is_legal(all_questions):
    for q in all_questions:
        assert q["verification_status"] in VALID_VERIFICATION_STATUS, (
            f"{q['question_id']} has illegal verification_status: {q['verification_status']}"
        )


def test_difficulty_is_legal(all_questions):
    for q in all_questions:
        assert q["difficulty"] in VALID_DIFFICULTY, f"{q['question_id']} has illegal difficulty: {q['difficulty']}"


def test_verified_questions_must_cite_a_source(all_questions):
    """Honesty rule: claiming VERIFIED_OFFICIAL / VERIFIED_DOCUMENTATION requires
    having source_refs. PROTOTYPE_ONLY (legacy M1 questions) and NEEDS_VERIFICATION
    are allowed to have empty source_refs — that is exactly the point of those two
    statuses existing, see docs/question-provenance-audit.md.
    """
    for q in all_questions:
        if q["verification_status"] in REQUIRES_SOURCE_REFS:
            assert q["source_refs"], (
                f"{q['question_id']} is {q['verification_status']} but has no source_refs"
            )
        assert isinstance(q["source_refs"], list)


def test_sources_are_official_mongodb_domains_only(all_questions):
    """An allowlist rule (more reliable than a blocklist of keywords — e.g. the
    legitimate official tool name "mongodump" itself contains "dump", so string
    blocklist matching would misfire): source_refs may only cite official domains
    (pages under www.mongodb.com or docs.mongodb.com), never exam dump sites,
    Quizlet, Reddit, or other unknown sources.
    """
    allowed_prefixes = ("https://www.mongodb.com/", "https://docs.mongodb.com/")
    for q in all_questions:
        for ref in q["source_refs"]:
            assert ref.startswith(allowed_prefixes), (
                f"{q['question_id']} cites a non-official source: {ref}"
            )


def test_every_domain_has_at_least_one_question(all_questions, flat_topics):
    topic_to_category = {t["topic_id"]: t["category"] for t in flat_topics}
    all_categories = {t["category"] for t in flat_topics}
    covered_categories = {topic_to_category[q["topic_code"]] for q in all_questions}
    missing = all_categories - covered_categories
    assert not missing, f"Domains with zero questions: {missing}"


def test_every_objective_has_at_least_the_minimum_questions(all_questions, objectives):
    """Every Objective needs at least 3 questions; exam_objective needs at least 8
    (per M11 requirements). An objective that falls short of the threshold should
    be filled in with questions honestly marked INSUFFICIENT_SOURCE_EVIDENCE in
    objectives, rather than being silently ignored — this checks directly against
    certification_objectives.json.
    """
    counts = Counter(q["objective_id"] for q in all_questions)
    for obj in objectives:
        oid = obj["objective_id"]
        n = counts.get(oid, 0)
        if obj["certification_relevance"] == "exam_objective":
            assert n >= 8, f"{oid} is exam_objective but only has {n} questions (need >= 8)"
        else:
            assert n >= 3, f"{oid} has only {n} questions (need >= 3)"


def test_question_map_stays_in_sync_with_questions(all_questions, question_map):
    """The set of question_codes in question_objective_map.json must exactly match
    questions/*.json, and mapped_objective_id must match the question's own
    objective_id field (to prevent the two data sources from drifting apart).
    """
    by_id = {q["question_id"]: q for q in all_questions}
    map_codes = {e["question_code"] for e in question_map}
    question_codes = set(by_id.keys())

    missing_from_map = question_codes - map_codes
    assert not missing_from_map, f"questions missing from question_objective_map.json: {missing_from_map}"

    extra_in_map = map_codes - question_codes
    assert not extra_in_map, f"question_objective_map.json references questions that don't exist: {extra_in_map}"

    for entry in question_map:
        q = by_id[entry["question_code"]]
        assert entry["mapped_objective_id"] == q["objective_id"], (
            f"{entry['question_code']}: question_objective_map says {entry['mapped_objective_id']}, "
            f"question itself says {q['objective_id']}"
        )


def test_total_question_count_meets_m11_target(all_questions):
    assert len(all_questions) >= 150, f"only {len(all_questions)} questions, M11 target is >= 150"


def test_overall_objective_coverage_is_full(objectives, question_map):
    overall = curriculum.compute_overall_coverage(objectives, question_map)
    assert overall["covered_objectives"] == overall["total_objectives"]
    assert overall["coverage_percent"] == 100.0


def test_shard_001_and_perf_001_exam_objectives_are_well_covered(all_questions):
    """M11's two top-priority objectives, DBA-SHARD-001 and DBA-PERF-001, must both have solid coverage."""
    counts = Counter(q["objective_id"] for q in all_questions)
    assert counts["DBA-SHARD-001"] >= 8
    assert counts["DBA-PERF-001"] >= 8
