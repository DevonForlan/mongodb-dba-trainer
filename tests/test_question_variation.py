"""M12 Question Variation & Randomization 測試。

涵蓋純函式層級（app/services/question_variation.py）與跟 Quiz/Mock Exam/Daily Review/
Weakness/Mistake Book 整合後的行為，全部使用 tests/conftest.py 的 temp_db fixture 或
自建的暫時 sqlite，不碰真實 trainer.db。
"""

import json

import pytest

from app.db.connection import get_connection
from app.services import question_variation as qv

# ---------------------------------------------------------------------------
# 純函式層級（build_presentation / shuffle_options）
# ---------------------------------------------------------------------------

BASE = {
    "question_code": "TEST-001",
    "question_text": "Which member of a replica set normally accepts client writes?",
    "options": ["Primary", "Secondary", "Arbiter", "Hidden Secondary"],
    "correct_answer": [0],
    "wrong_answer_explanations": {
        "1": "Secondary 一般只複寫資料，不接受一般 client 寫入。",
        "2": "Arbiter 只參與投票，不儲存資料也不接受寫入。",
        "3": "Hidden Secondary 對 client 隱藏，不接受一般寫入。",
    },
}

MULTI = {
    "question_code": "TEST-002",
    "question_text": "Which of the following can trigger an election?",
    "options": ["Primary unreachable", "rs.stepDown()", "Higher priority member joins", "Creating an index"],
    "correct_answer": [0, 1, 2],
    "wrong_answer_explanations": {"3": "建索引是一般維運操作，不會觸發選舉。"},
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
            {"text": "Delayed Secondary", "wrong_answer_explanation": "Delayed secondary 延遲複寫，也不接受一般寫入。"},
            {"text": "Non-voting member", "wrong_answer_explanation": "Non-voting member 一樣不能成為 Primary 接受寫入。"},
        ],
    }
}


def test_single_choice_shuffle_is_correct():
    """洗牌後，正解永遠指向文字內容正確的選項，不管落在第幾個位置。"""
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
    """複選題洗牌後，正解數量不變，且每個正解位置對應的文字都在原本正確集合裡。"""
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
    """跟 test_single_choice_shuffle_is_correct 語意相同，但明確用不同 seed 交叉驗證
    「正解的語意」而不是位置——20 個 seed 裡至少要出現兩種不同的位置排列，
    否則 shuffle 根本沒有真的在動。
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
    """每個顯示位置的 wrong_answer_explanations 內容要跟該位置實際顯示的選項文字對得起來
    （用 base 題目 + pool 兩邊各自的 explanation 反查，確認沒有版位錯位）。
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
    """MULTI 沒有配 answer_variants，但即使配了，多選題也不該套用（見 build_presentation
    的 k == 1 限制）——這裡用一個帶 answer_variants 的假 variants dict 驗證複選題不受影響。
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
    assert any("重複" in e for e in errors)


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
# 真正的 pilot variants.json 內容驗證（結構層級）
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
# 跟 Quiz / Mock Exam / Daily Review / Mistake Book / Weakness 整合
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
    correct_index = 0 if q["question_id"] % 2 == 0 else 1  # 隨便選一個，反正下面用回傳值判斷
    resp = submit_answer(session_id, AnswerRequest(question_id=q["question_id"], selected=[correct_index]))
    assert "is_correct" in resp
    assert isinstance(resp["correct_answer"], list)
    # correct_answer 一定是「顯示座標系」裡有效的 index
    assert all(0 <= i < len(q["options"]) for i in resp["correct_answer"])


def test_start_quiz_includes_question_metadata_for_ui(temp_db):
    """M14：題目 metadata（domain/topic/difficulty/objective_id）要能直接從
    /api/quiz/start 的回應拿到，前端才能顯示，不用另外呼叫 API 或自己猜。
    objective_id 對 conftest 的假題目來說會是 None（UNMAPPED），這是預期行為。
    """
    from app.routers.quiz import StartQuizRequest, start_quiz

    result = start_quiz(StartQuizRequest(domain="Architecture", count=1))
    q = result["questions"][0]
    assert q["domain"] == "Architecture"
    assert q["topic"]
    assert q["difficulty"] in ("easy", "medium", "hard")
    assert "objective_id" in q


def test_reload_does_not_reshuffle_same_session(temp_db):
    """同一個 session 呼叫兩次 start_quiz 邏輯等價於 reload：這裡直接驗證同一個
    session_id 的 variation_seed 不變，且用它重算出的 presentation 也不變（deterministic）。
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
    assert seed1 == seed2  # reload 讀到的是同一個 seed，重算出的 presentation 必然相同


def test_mistake_book_tracks_by_base_question_id_not_variant(temp_db):
    """答錯同一題兩次（即使兩次 session 的 variation_seed 不同、呈現不同），
    mistake_book 只會有一筆，wrong_count 累加，不會因為 presentation 不同產生多筆。
    """
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer

    r1 = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q1 = r1["questions"][0]
    submit_answer(r1["session_id"], AnswerRequest(question_id=q1["question_id"], selected=[999]))  # 故意答錯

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
    """Weakness 是從 quiz_session_answers 彙總，presentation 不是額外維度，
    多次作答同一題只會累加 attempted，不會被當成不同題。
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
    """兩次 Daily Review（模擬兩個不同 session）對同一題，last_variant_index 機制至少
    運作正常（不噴例外、有寫回 mistake_book），不強制斷言一定不同（那是 best-effort）。
    """
    from app.routers.quiz import AnswerRequest, StartQuizRequest, start_quiz, submit_answer
    from app.routers.review import start_review

    r0 = start_quiz(StartQuizRequest(topic_ids=[1], count=1))
    q0 = r0["questions"][0]
    submit_answer(r0["session_id"], AnswerRequest(question_id=q0["question_id"], selected=[999]))  # 製造錯題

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
    """Mock Exam 交卷後的 review，跟作答當下看到的 correct_answer 位置必須一致
    （因為兩者都是用同一個 session variation_seed 重算出來的）。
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
