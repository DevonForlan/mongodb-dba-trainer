"""M12 Question Presentation Variation: renders a Base Question into "how it
should be shown this time".

Design principles (avoiding runtime LLM rewriting of questions):
- Every wording variant / distractor pool entry is content that was **written
  and vetted ahead of time during development**, stored in
  `questions/variants/pilot.json` — runtime only selects among them, never
  generates new content.
- Option order is always shuffled at runtime (shuffle_options), applied
  uniformly across every mode (Practice / Weak Review / Daily Review / Mock
  Exam), so no pre-authored content is needed for it.
- Correctness is judged entirely within "this presentation's" coordinate
  system (see build_presentation's correct_answer field, which is "the index
  of the option as shown this time") — it never depends on the Base
  Question's original option order in the database, and the shuffled order
  never needs to be persisted separately: given just (variation_seed,
  question_code), the exact same presentation can always be recomputed, so
  reload/review rely on recomputation, not on a saved record.
- variation_seed is a random integer generated when each session is created;
  the same session recomputes the same result for the same question every
  time (deterministic), while different sessions (different seeds) will
  typically compute different results.
- When variation_seed is None (sessions created before M12), the returned
  presentation is exactly the Base Question's original content in its
  original order — no shuffling, no wording variation. This is a deliberate
  backward-compat fallback.
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
VARIANTS_PATH = ROOT / "questions" / "variants" / "pilot.json"

_variants_cache: dict | None = None


def load_variants(force_reload: bool = False) -> dict:
    """Reads `questions/variants/pilot.json` (returns an empty dict if it doesn't
    exist). There's a simple in-process cache — if a test needs to swap content,
    use force_reload=True, or just pass the variants argument directly to the
    functions below.
    """
    global _variants_cache
    if _variants_cache is None or force_reload:
        if VARIANTS_PATH.exists():
            _variants_cache = json.loads(VARIANTS_PATH.read_text(encoding="utf-8"))
        else:
            _variants_cache = {}
    return _variants_cache


def _seeded_rng(variation_seed: int | None, question_code: str) -> random.Random | None:
    """Each (variation_seed, question_code) pair maps to its own independent
    RNG stream. Returns None when variation_seed is None (callers use this to
    take the no-variation fallback path).
    """
    if variation_seed is None:
        return None
    return random.Random(f"{variation_seed}:{question_code}")


def shuffle_options(n: int, rng: random.Random | None) -> list[int]:
    """Returns a permutation of length n: order[display_position] = pre_shuffle_index.
    Returns the identity permutation (no shuffling) when rng is None — used for
    the legacy-session fallback.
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
    """Turns a Base Question into "how it should be shown this time".

    The input options/correct_answer/wrong_answer_explanations are all the
    Base Question's original (canonical) content from `questions.*`, with
    indices that correspond to each other (matching the questions/*.json
    format exactly).

    Returns:
        {
            "question_text": str,                       # the question text shown this time (may be a variant)
            "options": list[str],                        # the option text shown this time, already shuffled
            "correct_answer": list[int],                  # correct index within "this presentation" (not the original DB index)
            "wrong_answer_explanations": dict[str, str],  # key is the index within "this presentation" (as a string)
            "question_variant_index": int,                # 0 = base wording, >=1 = which variant was used
        }

    Checking correctness only requires comparing the user's chosen index
    against the correct_answer returned here — both live in the same
    "this presentation" coordinate system, no conversion back to the original
    DB index is needed.
    """
    variants = variants if variants is not None else load_variants()
    entry = variants.get(question_code) or {}
    if entry.get("variation_status") == "VARIATION_NOT_RECOMMENDED":
        entry = {}

    rng = _seeded_rng(variation_seed, question_code)

    correct_set = sorted(set(correct_answer))
    k = len(correct_set)

    # 1) Correct-answer text (may apply answer_variants; only done for single-answer
    #    questions, to avoid complicating the semantics of multi-select questions)
    correct_texts = []
    for idx in correct_set:
        text = options[idx]
        answer_variants = entry.get("answer_variants") or []
        if rng is not None and k == 1 and answer_variants:
            text = rng.choice([text] + answer_variants)
        correct_texts.append(text)

    # 2) Wrong-option pool: the canonical wrong options + any extra distractor_pool from variants.json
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

    # 3) Question text (may apply question_variants), while also handling Daily
    #    Review's "avoid picking the same variant twice in a row" requirement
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

    # 4) Assemble the "pre-shuffle" list: correct-answer slots first (0..k-1),
    #    wrong-answer slots after, then shuffle the whole thing together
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
    """Only returns "which question wording variant would be picked", without
    assembling the full presentation. For callers that only need the variant
    index and not the full presentation (no caller currently needs this on its
    own — it's kept because the acceptance requirements explicitly list the
    function name select_variant()).
    """
    variants = variants if variants is not None else load_variants()
    entry = variants.get(question_code) or {}
    question_variants = entry.get("question_variants") or []
    rng = _seeded_rng(variation_seed, question_code)
    if rng is None or not question_variants:
        return 0
    return rng.randrange(len(question_variants) + 1)


def validate_question_variant(question_code: str, entry: dict, base_options: list[str]) -> list[str]:
    """Structural validation only (does not check for semantic drift — that
    requires human judgment, see docs/question-variation-review.md).
    Returns a list of errors; an empty list means it passed.
    """
    errors: list[str] = []
    status = entry.get("variation_status")
    if status == "VARIATION_NOT_RECOMMENDED":
        if not entry.get("reason"):
            errors.append(f"{question_code}: VARIATION_NOT_RECOMMENDED but no reason given")
        return errors

    if status != "PILOT":
        errors.append(f"{question_code}: unknown variation_status: {status}")

    seen_texts = {opt.strip().lower() for opt in base_options}

    for i, qv in enumerate(entry.get("question_variants") or []):
        if not isinstance(qv, str) or not qv.strip():
            errors.append(f"{question_code}: question_variants[{i}] is an empty string")

    for i, av in enumerate(entry.get("answer_variants") or []):
        if not isinstance(av, str) or not av.strip():
            errors.append(f"{question_code}: answer_variants[{i}] is an empty string")

    pool = entry.get("distractor_pool") or []
    pool_texts = []
    for i, d in enumerate(pool):
        text = d.get("text", "")
        explanation = d.get("wrong_answer_explanation", "")
        if not text or not text.strip():
            errors.append(f"{question_code}: distractor_pool[{i}] has no text")
        if not explanation or not explanation.strip() or len(explanation.strip()) < 5:
            errors.append(f"{question_code}: distractor_pool[{i}] is missing a meaningful wrong_answer_explanation")
        normalized = text.strip().lower()
        if normalized in seen_texts:
            errors.append(f"{question_code}: distractor_pool[{i}] duplicates an existing option: {text!r}")
        if normalized in pool_texts:
            errors.append(f"{question_code}: distractor_pool[{i}] duplicates another entry in the same pool: {text!r}")
        pool_texts.append(normalized)

    return errors
