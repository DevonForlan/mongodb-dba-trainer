"""Weakness score 計算邏輯：純函式，不碰 DB，方便單獨測試。

weakness_score（0~100，愈高愈弱）由三個訊號組成：

1. 整體正確率（accuracy）——最基本的表現指標。
2. 最近表現（recent accuracy）——最近 RECENT_WINDOW 次作答的正確率，
   讓分數能反映「最近進步了」或「最近退步了」，而不是只看從頭到尾的平均。
3. 是否重複答錯同一 topic 裡的題目（repeat_wrong_ratio）——同一題錯兩次以上，
   代表對某個概念有持續性的誤解，而不是一次失誤。

再套用 sample-size 的信心係數：作答題數愈少，分數愈往中性值（NEUTRAL_PRIOR）收斂，
避免「只答 1 題且答錯」就直接被判定為最高等級的弱點。
"""

MIN_SAMPLES_FOR_CONFIDENCE = 8
"""作答題數達到這個門檻以上，才完全採信計算出的分數（大約一次完整練習的量）。"""

RECENT_WINDOW = 5
"""「最近表現」取最近幾次作答。"""

NEUTRAL_PRIOR = 50.0
"""樣本不足時的中性假設：不預設使用者強，也不預設使用者弱。"""

OVERALL_WEIGHT = 0.6
RECENT_WEIGHT = 0.4
REPEAT_WRONG_MAX_BONUS = 20.0
"""同一 topic 的題目全部都被重複答錯時，最多再加多少分。"""

WEAK_THRESHOLD = 60
MODERATE_THRESHOLD = 35


def compute_weakness_score(
    attempted: int,
    correct: int,
    recent_attempted: int = 0,
    recent_correct: int = 0,
    repeat_wrong_ratio: float = 0.0,
) -> float | None:
    """回傳 0~100 的 weakness_score，attempted == 0 時回傳 None（代表沒有資料可算）。"""
    if attempted <= 0:
        return None

    accuracy = correct / attempted
    overall_weakness = (1 - accuracy) * 100

    if recent_attempted > 0:
        recent_accuracy = recent_correct / recent_attempted
        recent_weakness = (1 - recent_accuracy) * 100
    else:
        recent_weakness = overall_weakness

    blended = OVERALL_WEIGHT * overall_weakness + RECENT_WEIGHT * recent_weakness
    blended += repeat_wrong_ratio * REPEAT_WRONG_MAX_BONUS
    blended = min(blended, 100.0)

    confidence = min(attempted / MIN_SAMPLES_FOR_CONFIDENCE, 1.0)
    score = confidence * blended + (1 - confidence) * NEUTRAL_PRIOR

    return round(max(0.0, min(100.0, score)), 1)


def classify_level(attempted: int, weakness_score: float | None) -> str:
    """weakness_score 對應的分類：Weak / Moderate / Strong / Not Enough Data。

    attempted == 0（或分數缺席）一律是 Not Enough Data，不可以被判定成 Strong。
    """
    if attempted <= 0 or weakness_score is None:
        return "Not Enough Data"
    if weakness_score >= WEAK_THRESHOLD:
        return "Weak"
    if weakness_score >= MODERATE_THRESHOLD:
        return "Moderate"
    return "Strong"
