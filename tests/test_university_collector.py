"""Tests for the MongoDB University Review Bank ingestion/dedup prototype.

All question content here is synthetic placeholder text written for this test —
none of it is real MongoDB University content (no browser-automation tool was
available yet to legitimately collect any real content; see
docs/university-review-bank-design.md).
"""

from datetime import datetime, timezone

import pytest

from scripts import university_collector as uc


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(uc, "LOCAL_DATA_ROOT", tmp_path / "mongodb_university")
    monkeypatch.setattr(uc, "COLLECTED_DIR", tmp_path / "mongodb_university" / "collected")
    return tmp_path


SAMPLE = {
    "course": "Sample Course: Metrics & Monitoring (placeholder)",
    "unit": "Unit 1: Placeholder Unit",
    "question_type": "single",
    "question": "Which placeholder command reports replica set status?",
    "options": [
        {"id": "a", "text": "placeholder.status()", "is_correct": None},
        {"id": "b", "text": "placeholder.conf()", "is_correct": None},
    ],
    "source_url": "https://example.invalid/university/placeholder",
}


def test_ingest_new_question_is_added():
    result = uc.ingest_question(dict(SAMPLE))
    assert result.action == "added"
    assert result.entry["first_seen"] == result.entry["last_seen"]
    assert result.entry["correct_option_ids"] is None  # never fabricated


def test_reingesting_identical_question_is_unchanged_but_bumps_last_seen():
    first = uc.ingest_question(dict(SAMPLE), now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    second = uc.ingest_question(dict(SAMPLE), now=datetime(2026, 1, 2, tzinfo=timezone.utc))

    assert second.action == "unchanged"
    assert second.fingerprint == first.fingerprint
    assert second.entry["first_seen"] == "2026-01-01T00:00:00+00:00"
    assert second.entry["last_seen"] == "2026-01-02T00:00:00+00:00"


def test_reingesting_with_newly_revealed_answer_updates_in_place():
    uc.ingest_question(dict(SAMPLE), now=datetime(2026, 1, 1, tzinfo=timezone.utc))

    answered = dict(SAMPLE)
    answered["selected_option_ids"] = ["a"]
    answered["correct_option_ids"] = ["a"]
    answered["explanation"] = "Placeholder explanation text revealed after answering."
    result = uc.ingest_question(answered, now=datetime(2026, 1, 3, tzinfo=timezone.utc))

    assert result.action == "updated"
    assert result.entry["correct_option_ids"] == ["a"]
    assert result.entry["explanation"] == "Placeholder explanation text revealed after answering."
    assert result.entry["first_seen"] == "2026-01-01T00:00:00+00:00"  # preserved

    stored = uc.load_all_collected()
    course_key = next(iter(stored))
    assert len(stored[course_key]) == 1  # no duplicate row was created


def test_whitespace_and_case_variation_still_dedupes_to_same_fingerprint():
    variant = dict(SAMPLE)
    variant["question"] = "  Which PLACEHOLDER command reports replica set status?  "
    fp1 = uc.compute_fingerprint(SAMPLE["course"], SAMPLE["unit"], SAMPLE["question"])
    fp2 = uc.compute_fingerprint(variant["course"], variant["unit"], variant["question"])
    assert fp1 == fp2


def test_different_unit_produces_different_fingerprint():
    other_unit = dict(SAMPLE)
    other_unit["unit"] = "Unit 2: A Different Placeholder Unit"
    fp1 = uc.compute_fingerprint(SAMPLE["course"], SAMPLE["unit"], SAMPLE["question"])
    fp2 = uc.compute_fingerprint(other_unit["course"], other_unit["unit"], other_unit["question"])
    assert fp1 != fp2


def test_missing_required_field_is_rejected():
    broken = dict(SAMPLE)
    del broken["question"]
    with pytest.raises(ValueError, match="missing required field"):
        uc.ingest_question(broken)


def test_invalid_question_type_is_rejected():
    broken = dict(SAMPLE)
    broken["question_type"] = "essay"
    with pytest.raises(ValueError, match="question_type must be one of"):
        uc.ingest_question(broken)


def test_select_all_that_apply_question_type_supported():
    multi = dict(SAMPLE)
    multi["question_type"] = "multiple"
    multi["options"] = [
        {"id": "a", "text": "Placeholder option A"},
        {"id": "b", "text": "Placeholder option B"},
        {"id": "c", "text": "Placeholder option C"},
    ]
    result = uc.ingest_question(multi)
    assert result.action == "added"
    assert result.entry["question_type"] == "multiple"


def test_separate_courses_are_stored_in_separate_files(tmp_path):
    uc.ingest_question(dict(SAMPLE))
    other = dict(SAMPLE)
    other["course"] = "A Totally Different Placeholder Course"
    other["question"] = "A different placeholder question entirely?"
    uc.ingest_question(other)

    stored = uc.load_all_collected()
    assert len(stored) == 2
