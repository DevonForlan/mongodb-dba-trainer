"""M9 Official Objective Mapping 的結構驗證。

純粹驗證 JSON 檔案本身的結構完整性與內部一致性（objective_id 是否唯一、
certification_relevance 是否合法、question mapping 是否都指向存在的 objective_id
等等），不碰任何 DB，也不驗證「這份 mapping 內容是否等於官方真正的 Study Guide」
——那件事無法自動化驗證，取決於 docs/certification-sources.md 記錄的人工調查過程。
"""

import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OBJECTIVES_PATH = PROJECT_ROOT / "curriculum" / "certification_objectives.json"
QUESTION_MAP_PATH = PROJECT_ROOT / "curriculum" / "question_objective_map.json"
QUESTIONS_DIR = PROJECT_ROOT / "questions"

VALID_RELEVANCE = {"exam_objective", "official_learning_path", "supporting_documentation", "NEEDS_VERIFICATION"}
VALID_CONFIDENCE = {"High", "Medium", "UNMAPPED"}
REQUIRED_OBJECTIVE_FIELDS = {
    "objective_id",
    "domain",
    "topic",
    "objective",
    "subtopics",
    "source_type",
    "source_refs",
    "certification_relevance",
}


@pytest.fixture(scope="module")
def objectives():
    return json.loads(OBJECTIVES_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def question_map():
    return json.loads(QUESTION_MAP_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def all_question_codes():
    codes = []
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        for q in json.loads(path.read_text(encoding="utf-8")):
            codes.append(q["question_id"])
    return codes


def test_objectives_json_is_a_list_of_well_formed_records(objectives):
    assert isinstance(objectives, list)
    assert len(objectives) > 0
    for obj in objectives:
        missing = REQUIRED_OBJECTIVE_FIELDS - obj.keys()
        assert not missing, f"{obj.get('objective_id', '<no id>')} missing fields: {missing}"


def test_objective_id_is_unique(objectives):
    ids = [obj["objective_id"] for obj in objectives]
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate objective_id: {duplicates}"


def test_objective_id_follows_stable_human_readable_convention(objectives):
    """DBA-<DOMAIN CODE>-### —不是資料庫的 auto-increment id，格式要人類可讀、可引用。"""
    import re

    pattern = re.compile(r"^DBA-[A-Z]+-\d{3}$")
    for obj in objectives:
        assert pattern.match(obj["objective_id"]), f"unexpected objective_id format: {obj['objective_id']}"


def test_certification_relevance_is_a_legal_value(objectives):
    for obj in objectives:
        assert obj["certification_relevance"] in VALID_RELEVANCE, (
            f"{obj['objective_id']} has illegal certification_relevance: {obj['certification_relevance']}"
        )


def test_no_empty_objective_description_or_domain_or_topic(objectives):
    for obj in objectives:
        assert obj["objective"].strip(), f"{obj['objective_id']} has empty objective text"
        assert obj["domain"].strip(), f"{obj['objective_id']} has empty domain"
        assert obj["topic"].strip(), f"{obj['objective_id']} has empty topic"


def test_subtopics_is_a_non_empty_list_of_non_empty_strings(objectives):
    for obj in objectives:
        assert isinstance(obj["subtopics"], list) and len(obj["subtopics"]) > 0, (
            f"{obj['objective_id']} has no subtopics"
        )
        for s in obj["subtopics"]:
            assert isinstance(s, str) and s.strip()


def test_every_objective_has_a_source_type(objectives):
    """每個 objective 都要標明資訊來源類型——即使是 NEEDS_VERIFICATION，也要說「為什麼不確定」，
    不能完全沒有 source_type。source_refs（實際連結）允許為空，因為 NEEDS_VERIFICATION 的
    本意就是「目前找不到可以引用的來源」，空清單本身就是誠實的資料，不是缺陷。
    """
    for obj in objectives:
        assert isinstance(obj["source_type"], str) and obj["source_type"].strip()
        assert isinstance(obj["source_refs"], list)


def test_exam_objective_relevance_requires_at_least_one_source_ref(objectives):
    """不能宣稱『這是確認的考試 objective』卻拿不出任何引用——這是 M9 最重要的誠實性檢查。"""
    for obj in objectives:
        if obj["certification_relevance"] == "exam_objective":
            assert len(obj["source_refs"]) > 0, (
                f"{obj['objective_id']} is marked exam_objective but has no source_refs"
            )


def test_question_map_entries_have_required_fields(question_map):
    required = {"question_code", "current_domain", "current_topic", "mapped_objective_id", "confidence", "issue"}
    for entry in question_map:
        missing = required - entry.keys()
        assert not missing, f"{entry.get('question_code')} missing fields: {missing}"


def test_question_map_confidence_is_legal(question_map):
    for entry in question_map:
        assert entry["confidence"] in VALID_CONFIDENCE, (
            f"{entry['question_code']} has illegal confidence: {entry['confidence']}"
        )


def test_unmapped_questions_have_null_objective_and_vice_versa(question_map):
    """UNMAPPED 必須明確可見：confidence == UNMAPPED 恰好對應 mapped_objective_id 是 null，
    不能一邊說 UNMAPPED 一邊偷偷塞一個 objective_id，也不能有 objective_id 是 null
    卻不誠實標成 UNMAPPED。
    """
    for entry in question_map:
        if entry["confidence"] == "UNMAPPED":
            assert entry["mapped_objective_id"] is None
        else:
            assert entry["mapped_objective_id"] is not None


def test_every_mapped_objective_id_exists_in_objectives_json(objectives, question_map):
    valid_ids = {obj["objective_id"] for obj in objectives}
    for entry in question_map:
        if entry["mapped_objective_id"] is not None:
            assert entry["mapped_objective_id"] in valid_ids, (
                f"{entry['question_code']} maps to unknown objective_id {entry['mapped_objective_id']}"
            )


def test_every_existing_question_is_present_in_the_question_map(all_question_codes, question_map):
    """避免以後新增題目卻忘記幫它做 objective mapping——這裡強制兩邊的題目清單要一致。"""
    mapped_codes = {entry["question_code"] for entry in question_map}
    missing = set(all_question_codes) - mapped_codes
    assert not missing, f"questions missing from question_objective_map.json: {missing}"

    extra = mapped_codes - set(all_question_codes)
    assert not extra, f"question_objective_map.json references questions that no longer exist: {extra}"
