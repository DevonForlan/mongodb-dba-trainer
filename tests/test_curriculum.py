"""M10 Curriculum Expansion 的結構驗證與 regression。

涵蓋兩件事：
1. curriculum/topics.json（M10 起為 Domain → Topic 巢狀結構）本身的結構完整性，
   以及跟 certification_objectives.json / question_objective_map.json 之間沒有 dangling reference。
2. Backward compatibility：M0-M8 既有 6 個 topic code 的 code/name/category/order_index
   必須維持不變，且新結構仍然可以正常 seed 進一組全新的暫時 SQLite（不是真實 trainer.db）。
"""

import json
import sqlite3
from pathlib import Path

import pytest

from app.db import seed as seed_module
from app.services import curriculum

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
QUESTIONS_DIR = PROJECT_ROOT / "questions"

LEGACY_TOPICS = {
    "ARCH-1": {"name": "Architecture Fundamentals", "category": "Architecture", "order_index": 1},
    "REPL-1": {"name": "Replication", "category": "Replication", "order_index": 2},
    "SEC-1": {"name": "Security", "category": "Security", "order_index": 3},
    "IDX-1": {"name": "Indexing", "category": "Indexing", "order_index": 4},
    "BKUP-1": {"name": "Backup & Restore", "category": "Backup", "order_index": 5},
    "PERF-1": {"name": "Performance", "category": "Performance", "order_index": 6},
}


@pytest.fixture(scope="module")
def domains():
    return curriculum.load_topics()


@pytest.fixture(scope="module")
def objectives():
    return curriculum.load_objectives()


@pytest.fixture(scope="module")
def question_map():
    return curriculum.load_question_map()


@pytest.fixture(scope="module")
def flat_topics(domains):
    return curriculum.flatten_topics(domains)


def test_domain_id_is_unique(domains):
    ids = [d["domain_id"] for d in domains]
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate domain_id: {duplicates}"


def test_topic_id_is_unique(flat_topics):
    ids = [t["topic_id"] for t in flat_topics]
    duplicates = {i for i in ids if ids.count(i) > 1}
    assert not duplicates, f"duplicate topic_id: {duplicates}"


def test_topic_ids_are_stable_strings_not_array_indexes(flat_topics):
    for t in flat_topics:
        assert isinstance(t["topic_id"], str) and t["topic_id"].strip()
        assert not t["topic_id"].isdigit(), f"topic_id looks like an array index: {t['topic_id']}"


def test_no_dangling_objective_id_in_topics(objectives, flat_topics):
    valid_ids = {o["objective_id"] for o in objectives}
    for t in flat_topics:
        for oid in t.get("objective_ids", []):
            assert oid in valid_ids, f"topic {t['topic_id']} references unknown objective_id {oid}"


def test_topic_certification_relevance_is_legal(flat_topics):
    for t in flat_topics:
        assert t["certification_relevance"] in curriculum.VALID_RELEVANCE, (
            f"topic {t['topic_id']} has illegal certification_relevance: {t['certification_relevance']}"
        )


def test_not_every_topic_is_upgraded_to_exam_objective(flat_topics):
    """M9/M10 的規則：exam_objective 只能是有直接證據的兩個 objective，不能把整份 curriculum 都升級。"""
    exam_objective_topics = [t for t in flat_topics if t["certification_relevance"] == "exam_objective"]
    assert 0 < len(exam_objective_topics) < len(flat_topics)


def test_every_mapped_question_objective_id_exists(objectives, question_map):
    valid_ids = {o["objective_id"] for o in objectives}
    for entry in question_map:
        if entry["mapped_objective_id"] is not None:
            assert entry["mapped_objective_id"] in valid_ids


def test_unmapped_questions_can_legally_exist(question_map):
    """UNMAPPED（mapped_objective_id is None）本身必須是合法狀態，不強制每題都要有 objective。"""
    unmapped = [e for e in question_map if e["mapped_objective_id"] is None]
    for entry in unmapped:
        assert entry["confidence"] == "UNMAPPED"


def test_validate_curriculum_reports_no_errors(domains, objectives, question_map):
    errors = curriculum.validate_curriculum(domains, objectives, question_map)
    assert errors == []


def test_legacy_topic_code_name_category_order_unchanged(flat_topics):
    """M0-M8 既有 6 個 topic 的 code/name/category/order_index 不能被 M10 改掉，
    否則既有 questions/quiz history/mistake_book/weakness 的關聯會全部跑掉。
    """
    by_code = {t["topic_id"]: t for t in flat_topics}
    for code, expected in LEGACY_TOPICS.items():
        assert code in by_code, f"legacy topic {code} missing after M10"
        actual = by_code[code]
        assert actual["topic"] == expected["name"]
        assert actual["category"] == expected["category"]
        assert actual["order_index"] == expected["order_index"]
        assert actual["legacy"] is True


def test_every_existing_question_topic_code_resolves_to_a_topic(flat_topics):
    valid_codes = {t["topic_id"] for t in flat_topics}
    for path in sorted(QUESTIONS_DIR.glob("*.json")):
        for q in json.loads(path.read_text(encoding="utf-8")):
            assert q["topic_code"] in valid_codes, (
                f"{q['question_id']} references unknown topic_code {q['topic_code']}"
            )


def test_new_topics_json_seeds_into_a_fresh_sqlite_db(tmp_path):
    """新的 Domain → Topic 巢狀結構仍然可以透過 app.db.seed 正常匯入 SQLite。"""
    db_path = tmp_path / "curriculum_seed_test.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    code_to_id = seed_module.seed_topics(conn)

    flat = curriculum.flatten_topics()
    assert len(code_to_id) == len(flat)
    for t in flat:
        assert t["topic_id"] in code_to_id

    seed_module.seed_questions(conn, code_to_id)
    question_count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    expected_count = sum(len(json.loads(p.read_text(encoding="utf-8"))) for p in QUESTIONS_DIR.glob("*.json"))
    assert question_count == expected_count

    conn.close()


def test_seeding_curriculum_twice_is_idempotent(tmp_path):
    """re-run seed 不應該產生重複列（upsert by code）。"""
    db_path = tmp_path / "curriculum_seed_idempotent.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    seed_module.seed_topics(conn)
    seed_module.seed_topics(conn)

    topic_count = conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
    assert topic_count == len(curriculum.flatten_topics())
    conn.close()


def test_domain_coverage_matches_certification_coverage_gap_report(objectives, question_map):
    """M9/M10 基準是 17/31 = 54.8%（0 題新增）。M11 起題庫擴充到 165 題，31 個 objective
    全部至少有題目覆蓋，見更新後的 docs/certification-coverage-gap.md。
    """
    overall = curriculum.compute_overall_coverage(objectives, question_map)
    assert overall["total_objectives"] == 31
    assert overall["covered_objectives"] == 31
    assert overall["coverage_percent"] == 100.0


def test_domain_coverage_reports_sharding_and_perf_gap(objectives, question_map):
    """M9/M10 時 Sharding 與 DBA-PERF-001 都是 0 題覆蓋的最高優先缺口；
    M11 已經補上（見 tests/test_question_bank.py 的
    test_shard_001_and_perf_001_exam_objectives_are_well_covered），這裡改成驗證
    兩者不再是 uncovered。
    """
    per_domain = curriculum.compute_domain_coverage(objectives, question_map)
    by_domain = {d["domain"]: d for d in per_domain}

    sharding = by_domain["Sharding"]
    assert sharding["covered_count"] == 3
    assert sharding["uncovered_count"] == 0

    idx_perf = by_domain["Indexing & Query Performance"]
    assert "DBA-PERF-001" not in idx_perf["uncovered_objective_ids"]


def test_rollup_relevance_picks_highest_confidence():
    assert curriculum.rollup_relevance(["DBA-BKUP-001", "DBA-SHARD-001"]) == "exam_objective"
    assert curriculum.rollup_relevance([]) is None
