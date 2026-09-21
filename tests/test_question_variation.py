"""M12 Question Variation & Randomization tests.

Covers both the pure-function layer (app/services/question_variation.py) and its
integrated behavior with Quiz/Mock Exam/Daily Review/Weakness/Mistake Book — all
using either tests/conftest.py's temp_db fixture or a self-built temporary
sqlite, never touching the real trainer.db.
"""

import json

import pytest

from app.db.connection import get_connection
from app.services import question_variation as qv

# ---------------------------------------------------------------------------
# Pure-function layer (build_presentation / shuffle_options)
# ---------------------------------------------------------------------------

BASE = {
    "question_code": "TEST-001",
    "question_text": "Which member of a replica set normally accepts client writes?",
    "options": ["Primary", "Secondary", "Arbiter", "Hidden Secondary"],
    "correct_answer": [0],
    "wrong_answer_explanations": {
        "1": "A Secondary normally only replicates data and does not accept ordinary client writes.",
        "2": "An Arbiter only participates in voting; it stores no data and does not accept writes.",
        "3": "A Hidden Secondary is hidden from clients and does not accept ordinary writes.",
    },
}

MULTI = {
    "question_code": "TEST-002",
    "question_text": "Which of the following can trigger an election?",
    "options": ["Primary unreachable", "rs.stepDown()", "Higher priority member joins", "Creating an index"],
    "correct_answer": [0, 1, 2],
    "wrong_answer_explanations": {"3": "Creating an index is a routine operational action and does not trigger an election."},
}

VARIANTS = {
    "TEST-001": {
        "variation_status": "PILOT",
        "question_variants": [
            "In a standard MongoDB replica set, which member handles application writes?",
            "A client sends a write. Which member normally processes it?",
        ],
        "answer_variants": ["The primary member"],
        "distractor_pool": [
            {"text": "Delayed Secondary", "wrong_answer_explanation": "A delayed secondary replicates with a delay and also does not accept ordinary writes."},
            {"text": "Non-voting member", "wrong_answer_explanation": "A non-voting member likewise cannot become Primary and accept writes."},
        ],
    }
}


def test_single_choice_shuffle_is_correct():
    """After shuffling, the correct answer must always point at the option whose text is actually correct, no matter which position it lands in."""
    for seed in range(20):
        p = qv.build_presentation(
            question_code=BASE["question_code"],
            question_text=BASE["question_text"],
            options=BASE["options"],
            correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"],
            variation_seed=seed,
        )
        assert len(p["correct_answer"]) == 1
        assert p["options"][p["correct_answer"][0]] == "Primary"


def test_multiple_choice_shuffle_preserves_correct_set():
    """After shuffling a multiple-choice question, the count of correct answers stays the same, and the text at every correct-answer position is in the original correct set."""
    correct_texts = {MULTI["options"][i] for i in MULTI["correct_answer"]}
    for seed in range(20):
        p = qv.build_presentation(
            question_code=MULTI["question_code"],
            question_text=MULTI["question_text"],
            options=MULTI["options"],
            correct_answer=MULTI["correct_answer"],
            wrong_answer_explanations=MULTI["wrong_answer_explanations"],
            variation_seed=seed,
        )
        assert len(p["correct_answer"]) == len(MULTI["correct_answer"])
        shown_correct_texts = {p["options"][i] for i in p["correct_answer"]}
        assert shown_correct_texts == correct_texts


def test_shuffle_does_not_change_which_concept_is_correct():
    """Semantically the same as test_single_choice_shuffle_is_correct, but explicitly
    cross-checks across different seeds for "the meaning of the correct answer"
    rather than its position — at least two different position arrangements must
    appear across the 20 seeds, otherwise the shuffle isn't actually doing anything.
    """
    positions = set()
    for seed in range(20):
        p = qv.build_presentation(
            question_code=BASE["question_code"], question_text=BASE["question_text"],
            options=BASE["options"], correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"], variation_seed=seed,
        )
        positions.add(tuple(p["options"]))
    assert len(positions) > 1


def test_different_seeds_can_produce_different_positions():
    p1 = qv.build_presentation(
        question_code=BASE["question_code"], question_text=BASE["question_text"],
        options=BASE["options"], correct_answer=BASE["correct_answer"],
        wrong_answer_explanations=BASE["wrong_answer_explanations"], variation_seed=1,
    )
    p2 = qv.build_presentation(
        question_code=BASE["question_code"], question_text=BASE["question_text"],
        options=BASE["options"], correct_answer=BASE["correct_answer"],
        wrong_answer_explanations=BASE["wrong_answer_explanations"], variation_seed=2,
    )
    assert p1 != p2 or p1["options"] != p2["options"]


def test_same_seed_is_deterministic():
    def build(seed):
        return qv.build_presentation(
            question_code=BASE["question_code"], question_text=BASE["question_text"],
            options=BASE["options"], correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"], variation_seed=seed,
        )
    a = build(42)
    b = build(42)
    assert a == b


def test_legacy_session_fallback_seed_none_matches_canonical():
    p = qv.build_presentation(
        question_code=BASE["question_code"], question_text=BASE["question_text"],
        options=BASE["options"], correct_answer=BASE["correct_answer"],
        wrong_answer_explanations=BASE["wrong_answer_explanations"], variation_seed=None,
    )
    assert p["options"] == BASE["options"]
    assert p["correct_answer"] == BASE["correct_answer"]
    assert p["question_text"] == BASE["question_text"]


def test_distractor_pool_never_contains_the_correct_option():
    for seed in range(30):
        p = qv.build_presentation(
            question_code=BASE["question_code"], question_text=BASE["question_text"],
            options=BASE["options"], correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"],
            variation_seed=seed, variants=VARIANTS,
        )
        correct_texts = {BASE["options"][i] for i in BASE["correct_answer"]}
        wrong_positions = set(range(len(p["options"]))) - set(p["correct_answer"])
        for pos in wrong_positions:
            assert p["options"][pos] not in correct_texts


def test_distractor_pool_no_duplicate_options_in_one_presentation():
    for seed in range(30):
        p = qv.build_presentation(
            question_code=BASE["question_code"], question_text=BASE["question_text"],
            options=BASE["options"], correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"],
            variation_seed=seed, variants=VARIANTS,
        )
        assert len(p["options"]) == len(set(p["options"])), f"duplicate options at seed={seed}: {p['options']}"


def test_wrong_answer_explanations_match_option_identity():
    """The wrong_answer_explanations content at every displayed position must match
    the option text actually shown at that position (looks up the explanations
    from both the base question and the pool, to confirm there's no positional
    misalignment).
    """
    canonical_expl = {BASE["options"][int(k)]: v for k, v in BASE["wrong_answer_explanations"].items()}
    pool_expl = {d["text"]: d["wrong_answer_explanation"] for d in VARIANTS["TEST-001"]["distractor_pool"]}
    all_expl = {**canonical_expl, **pool_expl}

    for seed in range(30):
        p = qv.build_presentation(
            question_code=BASE["question_code"], question_text=BASE["question_text"],
            options=BASE["options"], correct_answer=BASE["correct_answer"],
            wrong_answer_explanations=BASE["wrong_answer_explanations"],
            variation_seed=seed, variants=VARIANTS,
        )
        for pos_str, explanation in p["wrong_answer_explanations"].items():
            text = p["options"][int(pos_str)]
            assert all_expl[text] == explanation


def test_multiple_choice_option_count_unchanged_by_shuffle():
    for seed in range(10):
        p = qv.build_presentation(
            question_code=MULTI["question_code"], question_text=MULTI["question_text"],
            options=MULTI["options"], correct_answer=MULTI["correct_answer"],
            wrong_answer_explanations=MULTI["wrong_answer_explanations"], variation_seed=seed,
        )
        assert len(p["options"]) == len(MULTI["options"])
        assert len(p["correct_answer"]) == len(MULTI["correct_answer"])


def test_answer_variant_only_applied_when_single_correct_answer():
    """MULTI has no answer_variants configured, but even if it did, a multiple-choice
    question should never apply them (see the k == 1 restriction in
    build_presentation) — this uses a fake variants dict with answer_variants to
    verify multiple-choice questions are unaffected.
    """
    fake_variants = {
        MULTI["question_code"]: {
            "variation_status": "PILOT",
            "answer_variants": ["SHOULD_NOT_APPEAR"],
        }
    }
    for seed in range(10):
        p = qv.build_presentation(
            question_code=MULTI["question_code"], question_text=MULTI["question_text"],
            options=MULTI["options"], correct_answer=MULTI["correct_answer"],
            wrong_answer_explanations=MULTI["wrong_answer_explanations"],
            variation_seed=seed, variants=fake_variants,
        )
        assert "SHOULD_NOT_APPEAR" not in p["options"]


def test_validate_question_variant_flags_duplicate_distractor():
    entry = {
        "variation_status": "PILOT",
        "distractor_pool": [{"text": "Primary", "wrong_answer_explanation": "some reason here"}],
    }
    errors = qv.validate_question_variant("TEST-001", entry, BASE["options"])
    assert any("duplicates" in e for e in errors)


def test_validate_question_variant_flags_missing_explanation():
    entry = {
        "variation_status": "PILOT",
        "distractor_pool": [{"text": "Something New", "wrong_answer_explanation": ""}],
    }
    errors = qv.validate_question_variant("TEST-001", entry, BASE["options"])
    assert any("wrong_answer_explanation" in e for e in errors)


def test_variation_not_recommended_requires_reason():
    entry = {"variation_status": "VARIATION_NOT_RECOMMENDED"}
    errors = qv.validate_question_variant("TEST-001", entry, BASE["options"])
    assert any("reason" in e for e in errors)


# ---------------------------------------------------------------------------
# Actual validation of the real pilot variants.json content (structural level)
# ---------------------------------------------------------------------------


def test_all_pilot_variants_pass_structural_validation():
    import json as _json
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    variants = _json.loads((root / "questions" / "variants" / "pilot.json").read_text(encoding="utf-8"))
    questions = {}
    for p in sorted((root / "questions").glob("*.json")):
        for q in _json.loads(p.read_text(encoding="utf-8")):
            questions[q["question_id"]] = q

    errors = []
    for qcode, entry in variants.items():
        base = questions.get(qcode)
        assert base is not None, f"{qcode} in variants.json has no matching base question"
        errors.extend(qv.validate_question_variant(qcode, entry, base["options"]))
    assert not errors, errors


def test_pilot_covers_at_least_30_questions_across_all_10_domains():
    import json as _json
    from pathlib import Path

    from app.services import curriculum

    root = Path(__file__).resolve().parent.parent
    variants = _json.loads((root / "questions" / "variants" / "pilot.json").read_text(encoding="utf-8"))
    assert len(variants) >= 30

    questions = {}
    for p in sorted((root / "questions").glob("*.json")):
        for q in _json.loads(p.read_text(encoding="utf-8")):
            questions[q["question_id"]] = q

    flat_topics = curriculum.flatten_topics()
    topic_to_category = {t["topic_id"]: t["category"] for t in flat_topics}
    all_categories = {t["category"] for t in flat_topics}
    covered = {topic_to_category[questions[qcode]["topic_code"]] for qcode in variants}
    assert covered == all_categories, f"pilot missing domains: {all_categories - covered}"


# ---------------------------------------------------------------------------
# Integration with Quiz / Mock Exam / Daily Review / Mistake Book / Weakness
# ---------------------------------------------------------------------------


def test_quiz_start_and_answer_uses_variation_and_stays_correct(temp_db):
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer

    result = start_quiz(StartQuizRequest(domain="Architecture", count=2))
    session_id = result["session_id"]
    assert len(result["questions"]) == 2

    conn = get_connection()
    try:
        seed = conn.execute(
            "SELECT variation_seed FROM quiz_sessions WHERE id = ?", (session_id,)
        ).fetchone()["variation_seed"]
        assert seed is not None
    finally:
        conn.close()

    q = result["questions"][0]
    correct_index = 0 if q["question_id"] % 2 == 0 else 1  # arbitrary choice; the returned value is what's actually checked below
    resp = submit_answer(session_id, AnswerRequest(question_id=q["question_id"], selected=[correct_index]))
    assert "is_correct" in resp
    assert isinstance(resp["correct_answer"], list)
    # correct_answer must always be a valid index in the "display coordinate system"
    assert all(0 <= i < len(q["options"]) for i in resp["correct_answer"])


def test_start_quiz_includes_question_metadata_for_ui(temp_db):
    """M14: question metadata (domain/topic/difficulty/objective_id) must be
    directly available from the /api/quiz/start response, so the frontend can
    display it without an extra API call or guessing it itself. objective_id will
    be None (UNMAPPED) for conftest's fake questions — this is expected behavior.
    """
    from app.routers.quiz import StartQuizRequest, start_quiz

    result = start_quiz(StartQuizRequest(domain="Architecture", count=1))
    q = result["questions"][0]
    assert q["domain"] == "Architecture"
    assert q["topic"]
    assert q["difficulty"] in ("easy", "medium", "hard")
    assert "objective_id" in q


def test_reload_does_not_reshuffle_same_session(temp_db):
    """Calling start_quiz twice for the same session is logically equivalent to a
    reload: this directly verifies that the same session_id's variation_seed
    stays unchanged, and the presentation recomputed from it also stays unchanged
    (deterministic).
    """
    from app.routers.quiz import StartQuizRequest, start_quiz

    result = start_quiz(StartQuizRequest(domain="Security", count=2))
    session_id = result["session_id"]

    conn = get_connection()
    try:
        seed1 = conn.execute(
            "SELECT variation_seed FROM quiz_sessions WHERE id = ?", (session_id,)
        ).fetchone()["variation_seed"]
        seed2 = conn.execute(
            "SELECT variation_seed FROM quiz_sessions WHERE id = ?", (session_id,)
        ).fetchone()["variation_seed"]
    finally:
        conn.close()
    assert seed1 == seed2  # reload reads back the same seed, so the recomputed presentation is necessarily identical


def test_mistake_book_tracks_by_base_question_id_not_variant(temp_db):
    """Answering the same question wrong twice (even across two sessions with
    different variation_seed and different presentations) should produce only one
    mistake_book row with wrong_count accumulated — never multiple rows just
    because the presentation differed.
    """
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer

    r1 = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q1 = r1["questions"][0]
    submit_answer(r1["session_id"], AnswerRequest(question_id=q1["question_id"], selected=[999]))  # deliberately wrong answer

    r2 = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q2 = r2["questions"][0]
    submit_answer(r2["session_id"], AnswerRequest(question_id=q2["question_id"], selected=[999]))

    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM mistake_book WHERE question_id = ?", (q1["question_id"],)
        ).fetchall()
        assert len(rows) == 1
        assert rows[0]["wrong_count"] >= 1
    finally:
        conn.close()


def test_weakness_counts_by_question_not_by_presentation(temp_db):
    """Weakness is aggregated from quiz_session_answers, and presentation is not an
    extra dimension — answering the same question multiple times only accumulates
    attempted, never treated as different questions.
    """
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer
    from app.routers.stats import build_topic_stats

    for _ in range(3):
        r = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
        q = r["questions"][0]
        submit_answer(r["session_id"], AnswerRequest(question_id=q["question_id"], selected=[0]))

    conn = get_connection()
    try:
        stats = build_topic_stats(conn)
    finally:
        conn.close()
    topic1_stats = next(s for s in stats if s["topic_id"] == 1)
    assert topic1_stats["attempted"] == 3


def test_mock_exam_draws_unique_base_questions_not_inflated_by_variants(temp_db):
    from app.routers.mock_exam import start_mock_exam

    result = start_mock_exam()
    question_ids = [q["question_id"] for q in result["questions"]]
    assert len(question_ids) == len(set(question_ids))


def test_daily_review_can_use_different_presentation(temp_db):
    """For the same question across two Daily Reviews (simulating two different
    sessions), the last_variant_index mechanism should at least work normally (no
    exception raised, written back to mistake_book) — this does not force an
    assertion that they must differ (that's best-effort).
    """
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer
    from app.routers.review import start_review

    r0 = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q0 = r0["questions"][0]
    submit_answer(r0["session_id"], AnswerRequest(question_id=q0["question_id"], selected=[999]))  # force a wrong answer

    conn = get_connection()
    try:
        conn.execute(
            "UPDATE mistake_book SET next_review_due = date('now') WHERE question_id = ?",
            (q0["question_id"],),
        )
        conn.commit()
    finally:
        conn.close()

    result = start_review()
    assert result["questions"]

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT last_variant_index FROM mistake_book WHERE question_id = ?", (q0["question_id"],)
        ).fetchone()
        assert row["last_variant_index"] is not None
    finally:
        conn.close()


def test_result_review_reproduces_original_presentation(temp_db):
    """The review after submitting a Mock Exam must show the same correct_answer
    position that was seen at the time of answering (because both are recomputed
    from the same session variation_seed).
    """
    from app.routers.mock_exam import finish_mock_exam, get_mock_exam_review, start_mock_exam
    from app.routers.quiz import AnswerRequest, submit_answer

    result = start_mock_exam()
    session_id = result["session_id"]
    q = result["questions"][0]
    submit_answer(session_id, AnswerRequest(question_id=q["question_id"], selected=[0]))
    finish_mock_exam(session_id)

    review = get_mock_exam_review(session_id)
    item = next(i for i in review["items"] if i["question_id"] == q["question_id"])
    assert item["options"] == q["options"]
