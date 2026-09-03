"""M5 Weakness Engine 的核心邏輯測試。

只測 app.services.weakness 的純函式，不碰 DB／HTTP —— 判分邏輯與
DB 查詢邏輯分開測試，符合 tests/README.md 的原則。
"""

from app.services.weakness import classify_level, compute_weakness_score


def test_case1_mostly_correct_is_low_weakness():
    """10 題中 8 對 2 錯，應該屬於較低 weakness（不是 Weak）。"""
    score = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    assert score is not None
    assert score < 40
    assert classify_level(10, score) in ("Strong", "Moderate")


def test_case2_mostly_wrong_is_clearly_higher_weakness():
    """10 題中 3 對 7 錯，weakness 應該明顯高於「大多答對」的情況。"""
    low_score = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    high_score = compute_weakness_score(attempted=10, correct=3, recent_attempted=10, recent_correct=3)
    assert high_score > low_score
    assert classify_level(10, high_score) == "Weak"


def test_case3_single_wrong_answer_is_not_maximum_weakness():
    """只有 1 題而且答錯，不能直接判定為 100 分（最高等級）的 weakness。"""
    score = compute_weakness_score(attempted=1, correct=0, recent_attempted=1, recent_correct=0)
    assert score is not None
    assert score < 100

    # 樣本不足時應該比同樣「全錯」但樣本充足的情況更接近中性值，而不是一樣極端。
    confident_all_wrong = compute_weakness_score(attempted=10, correct=0, recent_attempted=10, recent_correct=0)
    assert score < confident_all_wrong


def test_case4_zero_attempts_is_not_enough_data_not_strong():
    """0 題作答必須是 Not Enough Data，不能顯示成 Strong。"""
    score = compute_weakness_score(attempted=0, correct=0)
    assert score is None
    level = classify_level(0, score)
    assert level == "Not Enough Data"
    assert level != "Strong"


def test_case5_lower_accuracy_topic_has_higher_weakness_score():
    """Topic A 正確率 30%，Topic B 正確率 80%，A 的 weakness_score 必須高於 B。"""
    score_a = compute_weakness_score(attempted=10, correct=3, recent_attempted=10, recent_correct=3)
    score_b = compute_weakness_score(attempted=10, correct=8, recent_attempted=10, recent_correct=8)
    assert score_a > score_b


def test_perfect_score_with_enough_samples_is_strong():
    score = compute_weakness_score(attempted=10, correct=10, recent_attempted=10, recent_correct=10)
    assert score == 0.0
    assert classify_level(10, score) == "Strong"


def test_repeat_wrong_increases_weakness_score():
    """同樣的 accuracy，重複答錯同一題的 topic 應該分數更高。"""
    without_repeat = compute_weakness_score(
        attempted=10, correct=5, recent_attempted=10, recent_correct=5, repeat_wrong_ratio=0.0
    )
    with_repeat = compute_weakness_score(
        attempted=10, correct=5, recent_attempted=10, recent_correct=5, repeat_wrong_ratio=1.0
    )
    assert with_repeat > without_repeat


def test_recent_performance_shifts_score_within_same_overall_accuracy():
    """整體正確率相同，但最近表現變差時，分數應該更高（更弱）。"""
    recently_improved = compute_weakness_score(attempted=10, correct=5, recent_attempted=5, recent_correct=5)
    recently_worse = compute_weakness_score(attempted=10, correct=5, recent_attempted=5, recent_correct=0)
    assert recently_worse > recently_improved


def test_low_sample_score_is_pulled_toward_neutral_prior():
    """樣本很少時，分數應該被拉往中性值（50），而不是直接呈現原始的 0 或 100。"""
    one_wrong = compute_weakness_score(attempted=1, correct=0)
    one_correct = compute_weakness_score(attempted=1, correct=1)
    assert 0 < one_wrong < 100
    assert 0 < one_correct < 100
    # 只有 1 題時樣本太少，兩種極端結果都不該被判定為最強或最弱等級。
    assert classify_level(1, one_wrong) not in ("Weak", "Strong", "Not Enough Data")
    assert classify_level(1, one_correct) not in ("Weak", "Strong", "Not Enough Data")
