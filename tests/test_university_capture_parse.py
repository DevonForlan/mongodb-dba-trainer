"""parse_question / _unit_title: pure functions of scripts/university_capture.py (synthetic data only)."""
from scripts.university_capture import _unit_title, parse_question

CTX = {"course": "Course X", "unit": "Lesson 1: A", "lesson": "Quiz", "source_url": "https://example.test/q"}


def _opt(i, text, resp=None, selected=False):
    return {"index": f"{i}.", "text": text, "response": resp, "selected": selected}


def test_correct_ids_come_only_from_site_feedback():
    d = {"question": "Pick one (Select one.)", "options": [
        _opt("a", "A", "Incorrect. nope", False), _opt("b", "B", "Correct. because", True)]}
    q = parse_question(d, CTX)
    assert q["correct_option_ids"] == ["b"] and q["selected_option_ids"] == ["b"]
    assert q["question_type"] == "single" and q["explanation"] == "because"
    assert q["captured_via"] == "dom-quiz-review"


def test_missing_feedback_means_correct_answer_not_captured():
    d = {"question": "Q?", "options": [_opt("a", "A"), _opt("b", "B")]}
    q = parse_question(d, CTX)
    assert q["correct_option_ids"] is None and q["explanation"] is None and q["feedback"] is None


def test_partial_feedback_is_not_guessed():
    d = {"question": "Q?", "options": [_opt("a", "A", "Correct. x"), _opt("b", "B")]}
    assert parse_question(d, CTX)["correct_option_ids"] is None  # not every option judged -> do not guess


def test_multiple_detected_from_stem_or_correct_count():
    two = {"question": "Q?", "options": [_opt("a", "A", "Correct. x"), _opt("b", "B", "Correct. y"), _opt("c", "C", "Incorrect. z")]}
    assert parse_question(two, CTX)["question_type"] == "multiple"
    stem = {"question": "Which apply? (Select all that apply.)", "options": [_opt("a", "A", "Correct. x"), _opt("b", "B", "Incorrect. y")]}
    assert parse_question(stem, CTX)["question_type"] == "multiple"


def test_unit_title_from_slug():
    assert _unit_title("lesson-5-embedding-and-referencing") == "Lesson 5: Embedding And Referencing"
    assert _unit_title("conclusion") == "Conclusion"


def test_output_passes_collector_validation():
    from scripts.university_collector import validate_raw_question
    d = {"question": "Q?", "options": [_opt("a", "A", "Incorrect. n"), _opt("b", "B", "Correct. y", True)]}
    assert validate_raw_question(parse_question(d, CTX))["correct_option_ids"] == ["b"]


def test_unattempted_question_has_no_answer_key_and_is_marked():
    d = {"question": "Q?", "options": [_opt("a", "A"), _opt("b", "B")]}
    q = parse_question(d, CTX)
    assert q["captured_via"] == "dom-quiz-unanswered"
    assert q["correct_option_ids"] is None and q["selected_option_ids"] is None


def test_start_control_never_matches_retake_or_submit():
    from scripts.university_capture import _START_RE
    assert _START_RE.match("Start Quiz") and _START_RE.match("Begin quiz")
    assert not _START_RE.match("Retake Quiz") and not _START_RE.match("Submit")
