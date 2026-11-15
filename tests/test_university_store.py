"""University Review store/API tests — synthetic placeholder content only, isolated tmp dir.
Covers insert/update/dedup/progress persistence, API behaviour, unavailable states, static
frontend wiring, and that University activity never touches Certification data.
"""

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.routers import university as api
from app.services import university_store as store
from scripts import university_collector as uc

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    root = tmp_path / "mongodb_university"
    monkeypatch.setattr(uc, "LOCAL_DATA_ROOT", root)
    monkeypatch.setattr(uc, "COLLECTED_DIR", root / "collected")
    monkeypatch.setattr(store, "DATA_DIR", root)
    store._sync_signature.clear()
    return root


def mk(question, *, course="Course A (placeholder)", unit="Unit 1", lesson="Lesson 1", qtype="single",
       correct=None, explanation=None, feedback=None):
    return {"course": course, "unit": unit, "lesson": lesson, "question_type": qtype, "question": question,
            "options": [{"id": "a", "text": "alpha"}, {"id": "b", "text": "beta"}, {"id": "c", "text": "gamma"}],
            "correct_option_ids": correct, "explanation": explanation, "feedback": feedback,
            "source_url": "https://example.invalid/q"}


def seed(*items):
    uc.ingest_batch(list(items))
    store._sync_signature.clear()


def only_fp():
    return api.items()["items"][0]["fingerprint"]


# ---------------------------------------------------------------- unavailable / empty states
def test_status_unavailable_when_no_local_data():
    s = api.get_status()
    assert s["available"] is False and s["reason"] == "no_data"
    assert api.courses() == []
    assert api.items()["items"] == []
    assert api.progress()["total"] == 0
    with pytest.raises(HTTPException) as e:
        api.random_item()
    assert e.value.status_code == 404


def test_corrupt_files_and_entries_do_not_crash(isolated):
    seed(mk("good question?"))
    (isolated / "collected" / "broken.json").write_text("{nope", encoding="utf-8")
    bad = [{"fingerprint": "x"}, "str", {"fingerprint": "y", "course": "c", "unit": "u", "question": "q",
                                          "question_type": "single", "options": "oops"}]
    (isolated / "collected" / "bad-entries.json").write_text(json.dumps(bad), encoding="utf-8")
    s = api.get_status()
    assert s["available"] and s["items"] == 1 and s["corrupt_files"] == 1 and s["corrupt_entries"] == 3


# ---------------------------------------------------------------- storage
def test_sync_is_idempotent_and_dedups():
    seed(mk("Q1?"), mk("Q2?"))
    assert store.sync(force=True)["items"] == 2
    assert store.sync(force=True)["items"] == 2
    seed(mk("q1?"))  # same question (case differs) -> same fingerprint
    assert store.sync(force=True)["items"] == 2


def test_incremental_update_flows_through_and_keeps_progress():
    seed(mk("Q1?"))
    fp = only_fp()
    api.answer(fp, api.AnswerRequest(selected=["a"]))  # answer not captured yet
    assert store.get_item(fp, count_seen=False)["progress"]["last_result"] == "unknown"
    seed(mk("Q1?", correct=["b"], explanation="why"))  # later collection reveals it
    item = store.get_item(fp, count_seen=False)
    assert item["correct_answer_captured"] and item["progress"]["attempts"] == 1  # progress survived re-sync
    assert store.reveal(fp)["explanation"] == "why"


def test_progress_persists_and_counts_attempts():
    seed(mk("Q1?", correct=["a"]))
    fp = only_fp()
    assert api.answer(fp, api.AnswerRequest(selected=["b"]))["result"] == "incorrect"
    assert api.answer(fp, api.AnswerRequest(selected=["a"]))["result"] == "correct"
    p = store.get_item(fp, count_seen=False)["progress"]
    assert (p["attempts"], p["correct_count"], p["incorrect_count"], p["last_result"]) == (2, 1, 1, "correct")
    api.reviewed(fp, api.ReviewedRequest(reviewed=True))
    p = store.get_item(fp, count_seen=False)["progress"]
    assert p["reviewed"] and p["last_reviewed_at"] and p["status"] == "reviewed"
    api.reviewed(fp, api.ReviewedRequest(reviewed=False))
    assert store.get_item(fp, count_seen=False)["progress"]["reviewed"] is False


def test_seen_count_increments_on_open_only():
    seed(mk("Q1?"))
    fp = only_fp()
    api.item_detail(fp)
    api.item_detail(fp)
    assert store.get_item(fp, count_seen=False)["progress"]["seen_count"] == 2
    store.reveal(fp)
    assert store.get_item(fp, count_seen=False)["progress"]["seen_count"] == 2
    assert store.get_item(fp, count_seen=False)["progress"]["attempts"] == 0


# ---------------------------------------------------------------- API
def test_list_filters_and_search():
    seed(mk("Alpha question?", course="C1", unit="U1", lesson="L1"),
         mk("Beta question?", course="C1", unit="U2", lesson="L2"),
         mk("Gamma question?", course="C2", unit="U1", lesson="L1"))
    assert api.items()["total"] == 3
    assert api.items(course="C1")["total"] == 2
    assert api.items(course="C1", unit="U2")["total"] == 1
    assert api.items(lesson="L1")["total"] == 2
    assert api.items(q="gamma question")["total"] == 1
    assert api.items(status="unseen")["total"] == 3
    with pytest.raises(HTTPException) as e:
        api.items(status="bogus")
    assert e.value.status_code == 400
    tree = {c["course"]: c for c in api.courses()}
    assert tree["C1"]["total"] == 2 and {u["unit"] for u in tree["C1"]["units"]} == {"U1", "U2"}


def test_detail_hides_answer_until_submit_or_reveal():
    seed(mk("Q1?", correct=["a"], explanation="because"))
    fp = only_fp()
    d = api.item_detail(fp)
    assert "correct_option_ids" not in d and "explanation" not in d
    res = api.answer(fp, api.AnswerRequest(selected=["a"]))
    assert res["correct_option_ids"] == ["a"] and res["explanation"] == "because"


def test_missing_answer_is_reported_not_guessed():
    seed(mk("Q1?"))
    fp = only_fp()
    res = api.answer(fp, api.AnswerRequest(selected=["a"]))
    assert res["result"] == "unknown" and res["correct_option_ids"] is None and res["correct_answer_captured"] is False
    assert res["explanation"] is None
    assert api.reveal(fp)["correct_option_ids"] is None
    assert store.progress_summary()["unknown_answer"] == 1


def test_answer_validation_and_not_found():
    seed(mk("Single?", correct=["a"]), mk("Multi?", qtype="multiple", correct=["a", "b"]))
    ids = {i["question"]: i["fingerprint"] for i in api.items()["items"]}
    with pytest.raises(HTTPException) as e:
        api.answer(ids["Single?"], api.AnswerRequest(selected=["zzz"]))
    assert e.value.status_code == 400
    with pytest.raises(HTTPException):
        api.answer(ids["Single?"], api.AnswerRequest(selected=["a", "b"]))
    assert api.answer(ids["Multi?"], api.AnswerRequest(selected=["b", "a"]))["result"] == "correct"
    assert api.answer(ids["Multi?"], api.AnswerRequest(selected=["a"]))["result"] == "incorrect"
    for fn in (api.item_detail, api.reveal):
        with pytest.raises(HTTPException) as e:
            fn("doesnotexist")
        assert e.value.status_code == 404
    with pytest.raises(HTTPException):
        api.answer("doesnotexist", api.AnswerRequest(selected=["a"]))


def test_random_respects_filters_and_exclusions():
    seed(mk("One?", course="C1"), mk("Two?", course="C1"), mk("Three?", course="C2"))
    for _ in range(10):
        assert api.random_item(course="C2")["question"] == "Three?"
    keys = [i["fingerprint"] for i in api.items(course="C1")["items"]]
    assert api.random_item(course="C1", exclude=keys[0])["fingerprint"] == keys[1]
    assert api.random_item(course="C1", exclude=",".join(keys))["fingerprint"] in keys


# ---------------------------------------------------------------- isolation from Certification
def test_university_activity_never_touches_certification_data(temp_db):
    from app.db import connection

    def snapshot():
        conn = sqlite3.connect(connection.DB_PATH)
        try:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
        finally:
            conn.close()

    before = snapshot()
    seed(mk("Q1?", correct=["a"]))
    fp = only_fp()
    api.answer(fp, api.AnswerRequest(selected=["a"]))
    api.reviewed(fp, api.ReviewedRequest(reviewed=True))
    assert snapshot() == before
    assert not any(t.startswith("university") for t in before)


def test_university_modules_do_not_import_certification_db():
    for mod in (store, api):
        src = Path(mod.__file__).read_text(encoding="utf-8")
        assert "app.db" not in src and "get_connection" not in src


# ---------------------------------------------------------------- frontend wiring (static checks)
def test_university_entry_exists_and_certification_practice_unchanged():
    shell = (STATIC / "js" / "shell.js").read_text(encoding="utf-8")
    assert 'key: "university"' in shell and "/university.html" in shell
    assert 'key: "practice", label: "Practice", href: "/index.html"' in shell
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "Certification Practice" in index and "/university.html" in index
    assert 'id="random-practice-list"' in index and 'id="domain-list"' in index
    assert "university" not in (STATIC / "app.js").read_text(encoding="utf-8").lower()


def test_university_page_states_and_safe_rendering():
    html = (STATIC / "university.html").read_text(encoding="utf-8")
    js = (STATIC / "university.js").read_text(encoding="utf-8")
    assert 'id="empty-view"' in html and "No University data yet" in js
    assert "Correct answer not captured" in js and "Explanation not captured" in js
    assert "/api/university" in js and "/api/quiz" not in js and "/api/mistakes" not in js
    assert "innerHTML = it." not in js and "innerHTML += " not in js


def test_gitignore_excludes_local_data():
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "local_data/" in gi


# ---------------------------------------------------------------- answer provenance (research overlay)
def _write_overlay(root, data):
    (root / "answer_research.json").write_text(json.dumps(data), encoding="utf-8")
    store._sync_signature.clear()


def test_provenance_platform_research_unresolved(isolated):
    seed(mk("platform q", correct=["a"]), mk("researched q"), mk("unresolved q"), mk("bad overlay q"))
    items = {i["question"]: i for i in api.items()["items"]}
    fp = {q: i["fingerprint"] for q, i in items.items()}
    _write_overlay(isolated, {
        fp["researched q"]: {"correct_option_ids": ["b"], "confidence": "medium", "provenance": "official_source_verified", "rationale": "why", "evidence_basis": "fetched",
                             "source_url": "https://example.invalid/doc"},
        fp["bad overlay q"]: {"correct_option_ids": ["zzz"], "confidence": "high"},          # ids not in options -> ignored
        fp["platform q"]: {"correct_option_ids": ["c"], "confidence": "high"},               # never overrides the platform answer
    })
    by_q = {i["question"]: i for i in api.items()["items"]}
    assert by_q["platform q"]["answer_provenance"] == "platform_verified"
    assert by_q["researched q"]["answer_provenance"] == "official_source_verified" and by_q["researched q"]["answer_confidence"] == "medium"
    assert by_q["unresolved q"]["answer_provenance"] == "unresolved" and not by_q["unresolved q"]["correct_answer_captured"]
    assert by_q["bad overlay q"]["answer_provenance"] == "unresolved"
    assert api.get_status()["provenance"] == {"platform_verified": 1, "official_source_verified": 1, "unresolved": 2}
    r = store.reveal(fp["researched q"])
    assert r["correct_option_ids"] == ["b"] and r["research"]["rationale"] == "why"
    assert store.reveal(fp["platform q"])["correct_option_ids"] == ["a"]


def test_legacy_and_unknown_provenance_values_degrade_to_research_inferred(isolated):
    seed(mk("legacy q"), mk("weird q"), mk("amb q"))
    fp = {i["question"]: i["fingerprint"] for i in api.items()["items"]}
    _write_overlay(isolated, {
        fp["legacy q"]: {"correct_option_ids": ["a"], "provenance": "research_verified", "confidence": "high"},
        fp["weird q"]: {"correct_option_ids": ["a"], "provenance": "platform_verified", "confidence": "high"},  # cannot self-promote
        fp["amb q"]: {"correct_option_ids": ["c"], "provenance": "ambiguous", "confidence": "low", "ambiguity_note": "a or c"},
    })
    by_q = {i["question"]: i for i in api.items()["items"]}
    assert by_q["legacy q"]["answer_provenance"] == "research_inferred"
    assert by_q["weird q"]["answer_provenance"] == "research_inferred"
    assert by_q["amb q"]["answer_provenance"] == "ambiguous"
    assert store.reveal(fp["amb q"])["research"]["ambiguity_note"] == "a or c"


def test_provenance_filter_and_ui_wiring(isolated):
    seed(mk("p q", correct=["a"]), mk("o q"), mk("i q"), mk("u q"))
    fp = {i["question"]: i["fingerprint"] for i in api.items()["items"]}
    _write_overlay(isolated, {fp["o q"]: {"correct_option_ids": ["b"], "provenance": "official_source_verified", "confidence": "high"},
                              fp["i q"]: {"correct_option_ids": ["c"], "provenance": "research_inferred", "confidence": "medium"}})
    qs = lambda **k: sorted(i["question"] for i in api.items(**k)["items"])
    assert qs(provenance="trusted") == ["o q", "p q"]
    assert qs(provenance="research_inferred") == ["i q"]
    assert qs(provenance="unresolved") == ["u q"]
    with pytest.raises(HTTPException):
        api.items(provenance="bogus")
    assert api.random_item(provenance="research_inferred")["fingerprint"] == fp["i q"]
    html = (STATIC / "university.html").read_text(encoding="utf-8")
    js = (STATIC / "university.js").read_text(encoding="utf-8")
    assert 'id="f-prov"' in html and 'id="uni-evidence"' in html and '$("f-prov")' in js
