"""M12 Question Presentation Variation：把一個 Base Question 呈現成「這一次要顯示的樣子」。

設計原則（避免 runtime LLM 改寫題目）：
- 所有 wording variant / distractor pool 都是**開發期預先寫好、驗證過**的內容，存在
  `questions/variants/pilot.json`，runtime 只挑選、不生成。
- Option 順序永遠是 runtime 洗牌（shuffle_options），套用在所有模式（Practice / Weak
  Review / Daily Review / Mock Exam），不需要預先authored 內容。
- 正確性判定完全在「這一次呈現」的座標系裡進行（見 build_presentation 的
  correct_answer 欄位是「這次顯示的第幾個選項」），不依賴 Base Question 在資料庫裡
  原始的選項順序，也不需要把選到的順序另外存回資料庫——只要有 (variation_seed,
  question_code) 就能重新算出完全一樣的呈現，reload / review 都靠重新計算，不是靠存檔。
- variation_seed 是每個 session 建立時隨機產生的整數；同一個 session 對同一題永遠重算出
  同一個結果（deterministic），不同 session（不同 seed）通常會算出不同結果。
- variation_seed 是 None 時（M12 之前建立的舊 session），回傳的呈現等於 Base Question
  原始內容、原始順序，不洗牌、不變換 wording——這是刻意的 backward-compat fallback。
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
VARIANTS_PATH = ROOT / "questions" / "variants" / "pilot.json"

_variants_cache: dict | None = None


def load_variants(force_reload: bool = False) -> dict:
    """讀取 `questions/variants/pilot.json`（不存在就回傳空 dict）。有簡單的 process 內快取，
    測試如果需要換內容請用 force_reload=True 或直接把 variants 參數傳給下面的函式。
    """
    global _variants_cache
    if _variants_cache is None or force_reload:
        if VARIANTS_PATH.exists():
            _variants_cache = json.loads(VARIANTS_PATH.read_text(encoding="utf-8"))
        else:
            _variants_cache = {}
    return _variants_cache


def _seeded_rng(variation_seed: int | None, question_code: str) -> random.Random | None:
    """每個 (variation_seed, question_code) 組合對應一個獨立的 RNG stream。
    variation_seed 是 None 就回傳 None（呼叫端據此走 no-variation 的 fallback 路徑）。
    """
    if variation_seed is None:
        return None
    return random.Random(f"{variation_seed}:{question_code}")


def shuffle_options(n: int, rng: random.Random | None) -> list[int]:
    """回傳長度 n 的排列：order[display_position] = pre_shuffle_index。
    rng 是 None 時回傳 identity（不洗牌），這是舊 session fallback 用的。
    """
    order = list(range(n))
    if rng is not None:
        rng.shuffle(order)
    return order


def build_presentation(
    *,
    question_code: str,
    question_text: str,
    options: list[str],
    correct_answer: list[int],
    wrong_answer_explanations: dict[str, str],
    variation_seed: int | None,
    variants: dict | None = None,
    avoid_question_variant_index: int | None = None,
) -> dict:
    """把一題 Base Question 轉成「這次要呈現的樣子」。

    輸入的 options/correct_answer/wrong_answer_explanations 都是 Base Question 在
    `questions.*` 裡的原始（canonical）內容，索引空間互相對應（跟 questions/*.json 的
    格式完全一致）。

    回傳：
        {
            "question_text": str,                       # 這次呈現的題目文字（可能是 variant）
            "options": list[str],                        # 這次呈現的選項文字，已經洗牌
            "correct_answer": list[int],                  # 正解在「這次呈現」的 index（不是 DB 原始 index）
            "wrong_answer_explanations": dict[str, str],  # key 是「這次呈現」的 index（字串）
            "question_variant_index": int,                # 0 = base wording，>=1 = 用了第幾個 variant
        }

    正確性判斷只需要比較使用者選的 index 跟這裡回傳的 correct_answer，兩者都在同一個
    「這次呈現」座標系裡，不需要換算回 DB 原始 index。
    """
    variants = variants if variants is not None else load_variants()
    entry = variants.get(question_code) or {}
    if entry.get("variation_status") == "VARIATION_NOT_RECOMMENDED":
        entry = {}

    rng = _seeded_rng(variation_seed, question_code)

    correct_set = sorted(set(correct_answer))
    k = len(correct_set)

    # 1) 正解文字（可能套用 answer_variants，只有單一正解時才做，避免多選題語意複雜化）
    correct_texts = []
    for idx in correct_set:
        text = options[idx]
        answer_variants = entry.get("answer_variants") or []
        if rng is not None and k == 1 and answer_variants:
            text = rng.choice([text] + answer_variants)
        correct_texts.append(text)

    # 2) 錯誤選項池：canonical 的錯誤選項 + variants.json 額外提供的 distractor_pool
    wrong_pool: list[tuple[str, str]] = []
    for idx in range(len(options)):
        if idx in correct_set:
            continue
        wrong_pool.append((options[idx], wrong_answer_explanations.get(str(idx), "")))
    for extra in entry.get("distractor_pool") or []:
        wrong_pool.append((extra["text"], extra["wrong_answer_explanation"]))

    n_wrong_needed = len(options) - k
    if rng is not None and len(wrong_pool) > n_wrong_needed:
        chosen_wrong = rng.sample(wrong_pool, n_wrong_needed)
    else:
        chosen_wrong = wrong_pool[:n_wrong_needed]

    # 3) 題目文字（可能套用 question_variants），順便處理 Daily Review 的「避免連續同一個 variant」
    question_variant_index = 0
    text = question_text
    question_variants = entry.get("question_variants") or []
    if rng is not None and question_variants:
        choices = [question_text] + question_variants
        pick = rng.randrange(len(choices))
        if (
            avoid_question_variant_index is not None
            and pick == avoid_question_variant_index
            and len(choices) > 1
        ):
            pick = (pick + 1) % len(choices)
        question_variant_index = pick
        text = choices[pick]

    # 4) 組出「洗牌前」清單：正解 slot 在前（0..k-1），錯誤 slot 在後，再統一洗牌
    assembled_texts = correct_texts + [w[0] for w in chosen_wrong]
    assembled_explanations: list[str | None] = [None] * k + [w[1] for w in chosen_wrong]

    order = shuffle_options(len(assembled_texts), rng)
    display_options = [assembled_texts[pre_idx] for pre_idx in order]
    display_correct = sorted(pos for pos, pre_idx in enumerate(order) if pre_idx < k)
    display_wrong_explanations = {
        str(pos): assembled_explanations[pre_idx]
        for pos, pre_idx in enumerate(order)
        if pre_idx >= k
    }

    return {
        "question_text": text,
        "options": display_options,
        "correct_answer": display_correct,
        "wrong_answer_explanations": display_wrong_explanations,
        "question_variant_index": question_variant_index,
    }


def select_variant(question_code: str, variation_seed: int | None, variants: dict | None = None) -> int:
    """只回傳「會選中第幾個 question wording variant」，不組完整 presentation。
    給只需要知道 variant index、不需要完整呈現的呼叫端用（目前沒有呼叫端需要單獨用它，
    保留是因為驗收要求裡明確列了 select_variant() 這個函式名稱）。
    """
    variants = variants if variants is not None else load_variants()
    entry = variants.get(question_code) or {}
    question_variants = entry.get("question_variants") or []
    rng = _seeded_rng(variation_seed, question_code)
    if rng is None or not question_variants:
        return 0
    return rng.randrange(len(question_variants) + 1)


def validate_question_variant(question_code: str, entry: dict, base_options: list[str]) -> list[str]:
    """結構驗證（不驗證語意漂移——那需要人工判斷，見 docs/question-variation-review.md）。
    回傳錯誤清單，空清單代表通過。
    """
    errors: list[str] = []
    status = entry.get("variation_status")
    if status == "VARIATION_NOT_RECOMMENDED":
        if not entry.get("reason"):
            errors.append(f"{question_code}: VARIATION_NOT_RECOMMENDED 但沒有寫 reason")
        return errors

    if status != "PILOT":
        errors.append(f"{question_code}: 未知的 variation_status: {status}")

    seen_texts = {opt.strip().lower() for opt in base_options}

    for i, qv in enumerate(entry.get("question_variants") or []):
        if not isinstance(qv, str) or not qv.strip():
            errors.append(f"{question_code}: question_variants[{i}] 是空字串")

    for i, av in enumerate(entry.get("answer_variants") or []):
        if not isinstance(av, str) or not av.strip():
            errors.append(f"{question_code}: answer_variants[{i}] 是空字串")

    pool = entry.get("distractor_pool") or []
    pool_texts = []
    for i, d in enumerate(pool):
        text = d.get("text", "")
        explanation = d.get("wrong_answer_explanation", "")
        if not text or not text.strip():
            errors.append(f"{question_code}: distractor_pool[{i}] 沒有 text")
        if not explanation or not explanation.strip() or len(explanation.strip()) < 5:
            errors.append(f"{question_code}: distractor_pool[{i}] 缺少有意義的 wrong_answer_explanation")
        normalized = text.strip().lower()
        if normalized in seen_texts:
            errors.append(f"{question_code}: distractor_pool[{i}] 跟既有選項重複: {text!r}")
        if normalized in pool_texts:
            errors.append(f"{question_code}: distractor_pool[{i}] 跟同一個 pool 裡的其他項目重複: {text!r}")
        pool_texts.append(normalized)

    return errors
