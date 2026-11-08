"""v2 collector hardening tests (synthetic placeholder data only, isolated tmp store)."""

import json

import pytest

from scripts import university_collector as uc


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(uc, "LOCAL_DATA_ROOT", tmp_path / "mongodb_university")
    monkeypatch.setattr(uc, "COLLECTED_DIR", tmp_path / "mongodb_university" / "collected")


def _q(**over):
    base = {
        "course": "Sample Course (placeholder)", "unit": "Unit 1", "question_type": "single",
        "question": "Which placeholder command reports status?",
        "options": [{"id": "a", "text": "alpha"}, {"id": "b", "text": "beta"}],
        "source_url": "https://example.invalid/university/placeholder",
    }
    base.update(over)
    return base


def test_v2_fields_are_stored():
    e = uc.ingest_question(_q(lesson="Lesson 2", feedback="Nice!", page_title="Quiz page", correct_option_ids=["a"],
                              selected_option_ids=["b"], explanation="because")).entry
    assert (e["schema_version"], e["lesson"], e["feedback"], e["page_title"]) == (2, "Lesson 2", "Nice!", "Quiz page")
    assert e["correct_option_ids"] == ["a"] and e["selected_option_ids"] == ["b"]


def test_unknown_fields_such_as_cookies_are_dropped_not_stored():
    r = uc.ingest_question(_q(cookie="SESSION=abc", authorization="Bearer zzz", raw_html="<div>x</div>"))
    assert "SESSION=abc" not in json.dumps(r.entry) and "raw_html" not in r.entry
    stored = next(uc.COLLECTED_DIR.glob("*.json")).read_text(encoding="utf-8")
    assert "SESSION=abc" not in stored and "Bearer zzz" not in stored


def test_correct_ids_must_reference_real_options():
    with pytest.raises(ValueError):
        uc.ingest_question(_q(correct_option_ids=["zzz"]))


def test_single_select_cannot_have_two_correct_answers():
    with pytest.raises(ValueError):
        uc.ingest_question(_q(correct_option_ids=["a", "b"]))


def test_duplicate_option_ids_and_too_few_options_rejected():
    with pytest.raises(ValueError):
        uc.ingest_question(_q(options=[{"id": "a", "text": "x"}, {"id": "a", "text": "y"}]))
    with pytest.raises(ValueError):
        uc.ingest_question(_q(options=[{"id": "a", "text": "x"}]))


def test_missing_answer_and_explanation_stay_none_never_guessed():
    e = uc.ingest_question(_q()).entry
    assert e["correct_option_ids"] is None and e["explanation"] is None and e["feedback"] is None


def test_batch_is_idempotent_and_isolates_bad_items():
    items = [_q(), _q(question="Second placeholder question?"), {"course": "x"}, "not-a-dict", _q(question_type="bogus")]
    first = uc.ingest_batch(items)
    assert (first.added, first.rejected) == (2, 3)
    second = uc.ingest_batch(items)
    assert (second.added, second.unchanged, second.rejected) == (0, 2, 3)
    assert sum(len(v) for v in uc.load_all_collected().values()) == 2


def test_incremental_fill_does_not_overwrite_known_value_with_empty():
    uc.ingest_question(_q(explanation="known", correct_option_ids=["a"]))
    r = uc.ingest_question(_q())  # later visit before answering: nothing revealed on the page
    assert r.entry["explanation"] == "known" and r.entry["correct_option_ids"] == ["a"]
    assert r.action == "unchanged"


def test_corrupt_store_file_is_moved_aside_not_crashing():
    uc.ingest_question(_q())
    next(uc.COLLECTED_DIR.glob("*.json")).write_text("{ this is not json", encoding="utf-8")
    assert uc.ingest_question(_q()).action == "added"
    assert list(uc.COLLECTED_DIR.glob("*.corrupt-*"))
    assert uc.load_all_collected()


def test_v1_entries_are_upgraded_in_place_without_duplicates():
    uc.ingest_question(_q())
    path = next(uc.COLLECTED_DIR.glob("*.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    for k in ("schema_version", "lesson", "feedback", "page_title", "captured_via"):
        data[0].pop(k, None)
    path.write_text(json.dumps(data), encoding="utf-8")
    r = uc.ingest_question(_q(lesson="L1"))
    assert r.action == "updated" and r.entry["schema_version"] == 2 and r.entry["lesson"] == "L1"
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 1


def test_ingest_file_handles_bad_json_bom_and_missing(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    assert uc.ingest_file(bad).rejected == 1
    ok = tmp_path / "ok.json"
    ok.write_text(json.dumps({"questions": [_q()]}), encoding="utf-8-sig")
    assert uc.ingest_file(ok).added == 1
    assert uc.ingest_file(tmp_path / "missing.json").rejected == 1


def test_stale_lock_is_broken(tmp_path):
    uc.COLLECTED_DIR.mkdir(parents=True)
    lock = uc.COLLECTED_DIR / ".store.lock"
    lock.write_text("")
    import os, time
    old = time.time() - 120
    os.utime(lock, (old, old))
    assert uc.ingest_question(_q()).action == "added"
