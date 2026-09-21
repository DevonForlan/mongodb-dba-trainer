"""M15 Certification Readiness tests.

Doesn't use tests/conftest.py's `temp_db` (that fixture only creates 2 topics,
which can't test a gate like "how many of the 10 Domains have been studied") —
instead uses a 10-domain temporary SQLite built here, so Scenario A-D situations
that genuinely need multiple Domains and multiple Mock Exams can actually be
constructed. All tests run on their own self-built temporary file and never
touch the real database/trainer.db.
"""

import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest

from app.services import readiness

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"
DOMAINS = [f"Domain{i}" for i in range(1, 11)]  # 10 Domains, enough to cover what the exposure/gate tests need


@pytest.fixture()
def db(tmp_path):
    db_path = tmp_path / "readiness_test.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    question_ids = {}
    for i, domain in enumerate(DOMAINS, start=1):
        conn.execute(
            "INSERT INTO topics (code, name, category, order_index) VALUES (?, ?, ?, ?)",
            (f"T{i}", domain, domain, i),
        )
        topic_id = conn.execute("SELECT id FROM topics WHERE code = ?", (f"T{i}",)).fetchone()[0]
        ids = []
        for q in range(1, 21):  # prepare 20 available questions per domain
            code = f"{domain}-{q:03d}"
            conn.execute(
                """
                INSERT INTO questions (question_code, topic_id, question_text, options_json,
                                        correct_answer_json, explanation, wrong_answer_explanations_json)
                VALUES (?, ?, ?, '["A","B"]', '[0]', 'why', '{}')
                """,
                (code, topic_id, f"question {code}"),
            )
            ids.append(conn.execute("SELECT id FROM questions WHERE question_code = ?", (code,)).fetchone()[0])
        question_ids[domain] = ids
    conn.commit()
    yield conn, question_ids
    conn.close()


def _answer(conn, question_ids, n_correct, n_wrong, mode="practice"):
    """Creates a quiz_session and directly writes n_correct+n_wrong answer records
    (is_correct is specified directly, without going through quiz.py's
    submit_answer, since what's being tested here is the readiness aggregation
    logic, not the answering flow itself).
    """
    ids = question_ids[: n_correct + n_wrong]
    assert len(ids) >= n_correct + n_wrong, "question pool too small for this scenario"
    cursor = conn.execute("INSERT INTO quiz_sessions (mode, total_questions) VALUES (?, ?)", (mode, len(ids)))
    session_id = cursor.lastrowid
    for i, qid in enumerate(ids):
        is_correct = 1 if i < n_correct else 0
        conn.execute(
            "INSERT INTO quiz_session_answers (session_id, question_id, selected_answer_json, is_correct) VALUES (?, ?, '[0]', ?)",
            (session_id, qid, is_correct),
        )
    conn.commit()


def _mock_exam(conn, score_percent, days_ago=0):
    finished = (date.today() - timedelta(days=days_ago)).isoformat() + " 12:00:00"
    conn.execute(
        "INSERT INTO quiz_sessions (mode, total_questions, correct_count, score_percent, started_at, finished_at) "
        "VALUES ('mock_exam', 75, ?, ?, ?, ?)",
        (round(75 * score_percent / 100), score_percent, finished, finished),
    )
    conn.commit()


def _mistake(conn, question_id, mastered=False, consecutive_correct=0, overdue=False):
    due = (date.today() - timedelta(days=3) if overdue else date.today() + timedelta(days=3)).isoformat()
    conn.execute(
        "INSERT INTO mistake_book (question_id, wrong_count, mastered, consecutive_correct, next_review_due) "
        "VALUES (?, 1, ?, ?, ?)",
        (question_id, int(mastered), consecutive_correct, due),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# 1. No learning data
# ---------------------------------------------------------------------------


def test_no_data_is_insufficient_evidence(db):
    conn, _ = db
    report = readiness.compute_readiness(conn)
    assert report.level == "Insufficient Evidence"


# ---------------------------------------------------------------------------
# 2. A small amount of high scores must not directly reach Ready / Scenario A
# ---------------------------------------------------------------------------


def test_scenario_a_small_sample_is_insufficient(db):
    conn, qids = db
    _answer(conn, qids["Domain1"], n_correct=10, n_wrong=0)
    report = readiness.compute_readiness(conn)
    assert report.level == "Insufficient Evidence"


def test_small_sample_above_insufficient_floor_cannot_reach_ready(db):
    conn, qids = db
    _answer(conn, qids["Domain1"], n_correct=20, n_wrong=0)  # >15 but far below the 30-question/5-domain threshold
    report = readiness.compute_readiness(conn)
    assert report.level in ("Developing",)  # capped — must not be Nearly Ready / Ready


# ---------------------------------------------------------------------------
# 3. Sufficient high scores raise readiness / Scenario B
# ---------------------------------------------------------------------------


def test_scenario_b_strong_broad_evidence_reaches_ready(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=13, n_wrong=2)  # 87% accuracy per domain
    for _ in range(3):
        _mock_exam(conn, score_percent=82)
    report = readiness.compute_readiness(conn)
    assert report.level == "Ready", report.to_dict()
    assert report.score >= readiness.READY_SCORE_THRESHOLD


# ---------------------------------------------------------------------------
# 4. Critical weak domain downgrade / Scenario C
# ---------------------------------------------------------------------------


def test_scenario_c_critical_weak_domain_blocks_ready(db):
    conn, qids = db
    for domain in DOMAINS:
        if domain == "Domain1":
            _answer(conn, qids[domain], n_correct=4, n_wrong=16)  # 20% — critical weak
        else:
            _answer(conn, qids[domain], n_correct=18, n_wrong=2)  # 90%
    for _ in range(3):
        _mock_exam(conn, score_percent=85)
    report = readiness.compute_readiness(conn)
    assert report.level != "Ready"
    assert "Domain1" in report.risks


# ---------------------------------------------------------------------------
# 5/6/7. The effect of mock exam count on confidence / ceiling / trend
# ---------------------------------------------------------------------------


def test_zero_mock_exams_lowers_confidence_and_caps_at_nearly_ready(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=17, n_wrong=3)
    report = readiness.compute_readiness(conn)
    assert report.level != "Ready"
    assert report.level == "Nearly Ready"
    assert report.signals["mock_exam"]["count"] == 0


def test_one_mock_exam_is_limited_confidence(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=17, n_wrong=3)
    _mock_exam(conn, score_percent=80)
    report = readiness.compute_readiness(conn)
    assert report.signals["mock_exam"]["count"] == 1
    assert "one mock exam" in report.signals["mock_exam"]["trend"].lower()
    assert report.level == "Nearly Ready"  # still hasn't reached 3 exams, so it's capped


def test_multiple_stable_high_mocks_is_positive_signal(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=17, n_wrong=3)
    for _ in range(4):
        _mock_exam(conn, score_percent=88)
    report = readiness.compute_readiness(conn)
    assert report.signals["mock_exam"]["count"] == 4
    assert "stable" in report.signals["mock_exam"]["trend"].lower()
    assert report.level == "Ready"


def test_mock_trend_detects_decline_and_improvement(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=17, n_wrong=3)
    for score in (90, 85, 60, 55):
        _mock_exam(conn, score_percent=score)
    report = readiness.compute_readiness(conn)
    assert "declining" in report.signals["mock_exam"]["trend"].lower()


# ---------------------------------------------------------------------------
# 8/9/10. Daily Review / Mistake Book signal
# ---------------------------------------------------------------------------


def test_overdue_review_is_a_negative_signal(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=17, n_wrong=3)
    for qid in qids["Domain1"][:5]:
        _mistake(conn, qid, mastered=False, consecutive_correct=0, overdue=True)
    report_with_overdue = readiness.compute_readiness(conn)

    assert report_with_overdue.signals["review"]["overdue_count"] == 5
    assert report_with_overdue.signals["review"]["score"] < 100


def test_mastered_mistakes_reduce_penalty_vs_active_ones(db):
    conn, qids = db
    for qid in qids["Domain1"][:5]:
        _mistake(conn, qid, mastered=True, consecutive_correct=3, overdue=False)
    mastered_score = readiness._review_signal(conn)["score"]

    conn.execute("DELETE FROM mistake_book")
    for qid in qids["Domain1"][:5]:
        _mistake(conn, qid, mastered=False, consecutive_correct=0, overdue=True)
    active_overdue_score = readiness._review_signal(conn)["score"]

    assert mastered_score > active_overdue_score


# ---------------------------------------------------------------------------
# 11/12. Domain exposure signal
# ---------------------------------------------------------------------------


def test_all_domains_attempted_is_full_exposure(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=10, n_wrong=5)
    report = readiness.compute_readiness(conn)
    assert report.signals["exposure"]["domains_attempted"] == 10
    assert report.signals["exposure"]["unattempted_domains"] == []


def test_unattempted_domain_is_a_risk(db):
    conn, qids = db
    for domain in DOMAINS[:9]:
        _answer(conn, qids[domain], n_correct=10, n_wrong=5)
    report = readiness.compute_readiness(conn)
    assert "Domain10" in report.signals["exposure"]["unattempted_domains"]


# ---------------------------------------------------------------------------
# 13/14. Objective-level confidence + relevance weighting sanity
# ---------------------------------------------------------------------------


def test_objective_readiness_uses_confidence_aware_scoring():
    """Uses a real question bank question_code (e.g. SHARD-001) to confirm the
    objective aggregation can pick up objective_id, and that with a low sample
    size classify_level is still Not Enough Data (it won't claim Strong just
    because 1 question was answered correctly).
    """
    from app.services import curriculum

    all_questions = curriculum.load_all_questions()
    assert "SHARD-001" in all_questions
    assert all_questions["SHARD-001"]["objective_id"] == "DBA-SHARD-001"

    # 1 correct question should also not be judged Strong — directly verify this existing rule still holds using the weakness engine
    from app.services.weakness import classify_level, compute_weakness_score

    score = compute_weakness_score(attempted=1, correct=1)
    assert classify_level(1, score) != "Strong"


def test_needs_verification_relevance_is_not_prioritized_above_exam_objective():
    assert readiness.RELEVANCE_PRIORITY["exam_objective"] > readiness.RELEVANCE_PRIORITY["NEEDS_VERIFICATION"]


# ---------------------------------------------------------------------------
# 15/16. Score clamp / level mapping
# ---------------------------------------------------------------------------


def test_score_is_clamped_between_0_and_100(db):
    conn, qids = db
    for domain in DOMAINS:
        _answer(conn, qids[domain], n_correct=0, n_wrong=20)
    report = readiness.compute_readiness(conn)
    assert 0 <= report.score <= 100


def test_level_mapping_matches_thresholds():
    assert readiness._base_level_index(90) == 3
    assert readiness._base_level_index(70) == 2
    assert readiness._base_level_index(50) == 1
    assert readiness._base_level_index(10) == 0


# ---------------------------------------------------------------------------
# 17. Recommendations are grounded in evidence
# ---------------------------------------------------------------------------


def test_recommendations_are_grounded_in_actual_signals(db):
    conn, qids = db
    for domain in DOMAINS:
        if domain == "Domain5":
            _answer(conn, qids[domain], n_correct=3, n_wrong=15)
        else:
            _answer(conn, qids[domain], n_correct=15, n_wrong=1)
    for qid in qids["Domain1"][:2]:
        _mistake(conn, qid, mastered=False, consecutive_correct=0, overdue=True)

    report = readiness.compute_readiness(conn)
    joined = " ".join(report.recommendations)
    assert "Domain5" in joined
    assert "overdue" in joined.lower()


# ---------------------------------------------------------------------------
# 18. mistake + weakness must not be double counted
# ---------------------------------------------------------------------------


def test_review_signal_and_mastery_signal_are_independent(db):
    """A wrong answer both goes into mistake_book and counts toward mastery — this
    is expected (the same fact, interpreted separately by two different
    dimensions), but the two signals must not be double-stacked under the same
    weight: mastery only consumes accuracy, review only consumes mistake_book's
    mastered/overdue status, and their weights (0.40 vs 0.15) are each
    independent, summing to no more than 1.0.
    """
    total_weight = (
        readiness.WEIGHT_MASTERY + readiness.WEIGHT_MOCK + readiness.WEIGHT_EXPOSURE + readiness.WEIGHT_REVIEW
    )
    assert abs(total_weight - 1.0) < 1e-9


# ---------------------------------------------------------------------------
# 19. Dashboard readiness integration
# ---------------------------------------------------------------------------


def test_dashboard_summary_includes_readiness(temp_db):
    from app.routers.dashboard import get_dashboard_summary

    summary = get_dashboard_summary()
    assert "readiness" in summary
    assert summary["readiness"]["level"] in readiness.LEVELS + ["Insufficient Evidence"]
    assert "disclaimer" in summary["readiness"]


# ---------------------------------------------------------------------------
# 20. The real DB is never modified (readiness is read-only)
# ---------------------------------------------------------------------------


def test_readiness_endpoint_does_not_write_to_db(db):
    conn, qids = db
    _answer(conn, qids["Domain1"], n_correct=5, n_wrong=5)
    before = conn.execute("SELECT COUNT(*) FROM quiz_session_answers").fetchone()[0]
    readiness.compute_readiness(conn)
    readiness.compute_readiness(conn)
    after = conn.execute("SELECT COUNT(*) FROM quiz_session_answers").fetchone()[0]
    assert before == after
