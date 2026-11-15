"""University Review store: a SEPARATE local SQLite database
(`local_data/mongodb_university/university.db`, git-ignored) that indexes the collector's
JSON files and keeps University-only review progress.

Why a separate DB file instead of `trainer.db`: University content and progress must never
be able to leak into Certification metrics (readiness, mastery, mock exam, weakness...) or
into anything that could be committed. Nothing in this module imports or touches
the Certification database layer.

Source of truth for question content = `collected/*.json` (written by
`scripts/university_collector.py`). The `university_items` table is a derived index that is
re-synced (upsert by fingerprint) whenever the JSON files change. `university_progress` is
the only state that lives solely in the DB, so it is never touched by a re-sync.

Schema versioning: `PRAGMA user_version` + the ordered `_MIGRATIONS` list.
"""

from __future__ import annotations

import json
import os
import random as _random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.environ.get("UNIVERSITY_DATA_DIR") or Path(__file__).resolve().parent.parent.parent / "local_data" / "mongodb_university")

_MIGRATIONS = [
    # v1
    """
    CREATE TABLE university_items (
        fingerprint TEXT PRIMARY KEY,
        course TEXT NOT NULL,
        unit TEXT NOT NULL,
        lesson TEXT,
        question_type TEXT NOT NULL CHECK (question_type IN ('single','multiple')),
        question TEXT NOT NULL,
        options_json TEXT NOT NULL,
        correct_json TEXT,
        explanation TEXT,
        feedback TEXT,
        source_url TEXT,
        first_seen TEXT,
        last_seen TEXT
    );
    CREATE INDEX idx_university_items_course ON university_items(course, unit, lesson);
    CREATE TABLE university_progress (
        fingerprint TEXT PRIMARY KEY,
        seen_count INTEGER NOT NULL DEFAULT 0,
        attempts INTEGER NOT NULL DEFAULT 0,
        correct_count INTEGER NOT NULL DEFAULT 0,
        incorrect_count INTEGER NOT NULL DEFAULT 0,
        last_selected_json TEXT,
        last_result TEXT CHECK (last_result IN ('correct','incorrect','unknown')),
        reviewed INTEGER NOT NULL DEFAULT 0,
        last_reviewed_at TEXT,
        last_answered_at TEXT,
        first_seen_at TEXT
    );
    """,
    # v2: answer provenance (platform_verified / research_verified / unresolved) for the answer shown to the learner
    """
    ALTER TABLE university_items ADD COLUMN answer_provenance TEXT;
    ALTER TABLE university_items ADD COLUMN answer_confidence TEXT;
    ALTER TABLE university_items ADD COLUMN research_json TEXT;
    """,
]

_sync_signature: dict[str, Any] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _db_path() -> Path:
    return DATA_DIR / "university.db"


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i in range(version, len(_MIGRATIONS)):
        conn.executescript(_MIGRATIONS[i])
        conn.execute(f"PRAGMA user_version = {i + 1}")
        conn.commit()
    return conn


def has_data_dir() -> bool:
    return (DATA_DIR / "collected").is_dir()


# ----------------------------------------------------------------------------- sync
def _valid_entry(e: Any) -> bool:
    if not isinstance(e, dict):
        return False
    if not all(isinstance(e.get(k), str) and e.get(k).strip() for k in ("fingerprint", "course", "unit", "question")):
        return False
    if e.get("question_type") not in ("single", "multiple"):
        return False
    opts = e.get("options")
    if not isinstance(opts, list) or len(opts) < 2:
        return False
    return all(isinstance(o, dict) and o.get("id") not in (None, "") and isinstance(o.get("text"), str) for o in opts)


def _collected_files() -> list[Path]:
    d = DATA_DIR / "collected"
    return sorted(d.glob("*.json")) if d.is_dir() else []


def _research_overlay() -> dict[str, dict]:
    """Locally researched answers (answer_research.json: fingerprint -> {correct_option_ids, confidence, ...})."""
    p = DATA_DIR / "answer_research.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


# Evidence taxonomy for an answer shown to the learner (strongest first). runtime_verified is reserved for answers
# reproduced against a real mongod; none exist yet (no server available when the bank was researched).
PROVENANCE = ("platform_verified", "official_source_verified", "runtime_verified", "research_inferred", "ambiguous", "unresolved")
_LEGACY = {"research_verified": "research_inferred"}


def _overlay_for(e: dict, overlay: dict) -> dict | None:
    r = overlay.get(e["fingerprint"])
    if not isinstance(r, dict):
        return None
    ids = r.get("correct_option_ids")
    opt_ids = {str(o["id"]) for o in e["options"]}
    if not isinstance(ids, list) or not ids or not {str(i) for i in ids} <= opt_ids:
        return None
    if (e["question_type"] == "single") != (len(ids) == 1):
        return None
    return r


def sync(force: bool = False) -> dict[str, int]:
    """Upsert collected JSON into the index. Cheap no-op when files are unchanged.
    Returns {"items": n, "corrupt_entries": n, "corrupt_files": n}."""
    files = _collected_files()
    sig = tuple((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in files)
    rp = DATA_DIR / "answer_research.json"
    sig += (("answer_research", rp.stat().st_mtime_ns, rp.stat().st_size) if rp.exists() else ("answer_research", 0, 0),)
    overlay = _research_overlay()
    key = str(DATA_DIR)
    cached = _sync_signature.get(key)
    if not force and cached and cached["sig"] == sig and _db_path().exists():
        return cached["result"]
    conn = _connect()
    corrupt_entries = corrupt_files = 0
    try:
        for p in files:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if not isinstance(data, list):
                    raise ValueError("not a list")
            except (ValueError, OSError):
                corrupt_files += 1
                continue
            for e in data:
                if not _valid_entry(e):
                    corrupt_entries += 1
                    continue
                correct = e.get("correct_option_ids")
                correct = correct if isinstance(correct, list) and correct else None
                prov, conf, research = None, None, None
                if correct:
                    prov = "platform_verified"
                else:
                    r = _overlay_for(e, overlay)
                    if r:
                        correct = [str(i) for i in r["correct_option_ids"]]
                        prov = _LEGACY.get(r.get("provenance"), r.get("provenance"))
                        if prov not in PROVENANCE[1:-1]:
                            prov = "research_inferred"
                        conf = r.get("confidence")
                        research = json.dumps({k: r.get(k) for k in ("rationale", "source_url", "evidence_basis", "researched_at",
                                                                      "quote", "ambiguity_note", "verified_by")},
                                              ensure_ascii=False)
                    else:
                        prov = "unresolved"
                conn.execute(
                    """
                    INSERT INTO university_items (fingerprint, course, unit, lesson, question_type, question,
                        options_json, correct_json, explanation, feedback, source_url, first_seen, last_seen,
                        answer_provenance, answer_confidence, research_json)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(fingerprint) DO UPDATE SET
                        course=excluded.course, unit=excluded.unit, lesson=excluded.lesson,
                        question_type=excluded.question_type, question=excluded.question,
                        options_json=excluded.options_json, correct_json=excluded.correct_json,
                        explanation=excluded.explanation, feedback=excluded.feedback,
                        source_url=excluded.source_url, first_seen=excluded.first_seen, last_seen=excluded.last_seen,
                        answer_provenance=excluded.answer_provenance, answer_confidence=excluded.answer_confidence,
                        research_json=excluded.research_json
                    """,
                    (e["fingerprint"], e["course"], e["unit"], e.get("lesson"), e["question_type"], e["question"],
                     json.dumps([{"id": str(o["id"]), "text": o["text"]} for o in e["options"]], ensure_ascii=False),
                     json.dumps(correct) if correct else None,
                     e.get("explanation") or None, e.get("feedback") or None, e.get("source_url"),
                     e.get("first_seen"), e.get("last_seen"), prov, conf, research),
                )
        conn.commit()
        n = conn.execute("SELECT COUNT(*) FROM university_items").fetchone()[0]
        prov = {r[0] or "unresolved": r[1] for r in conn.execute(
            "SELECT answer_provenance, COUNT(*) FROM university_items GROUP BY answer_provenance")}
    finally:
        conn.close()
    result = {"items": n, "corrupt_entries": corrupt_entries, "corrupt_files": corrupt_files, "provenance": prov}
    _sync_signature[key] = {"sig": sig, "result": result}
    return result


# ----------------------------------------------------------------------------- queries
_STATUS_SQL = {
    "unseen": "COALESCE(p.seen_count,0) = 0",
    "answered": "COALESCE(p.attempts,0) > 0",
    "correct": "p.last_result = 'correct'",
    "incorrect": "p.last_result = 'incorrect'",
    "reviewed": "COALESCE(p.reviewed,0) = 1",
    "needs_review": "p.last_result IN ('incorrect','unknown') AND COALESCE(p.reviewed,0) = 0",
}


def _item_status(row: sqlite3.Row) -> str:
    if row["reviewed"]:
        return "reviewed"
    if row["last_result"]:
        return row["last_result"]
    return "seen" if (row["seen_count"] or 0) else "unseen"


def _public_item(row: sqlite3.Row, *, reveal: bool = False) -> dict[str, Any]:
    correct = json.loads(row["correct_json"]) if row["correct_json"] else None
    item = {
        "fingerprint": row["fingerprint"], "course": row["course"], "unit": row["unit"], "lesson": row["lesson"],
        "question_type": row["question_type"], "question": row["question"],
        "options": json.loads(row["options_json"]), "source_url": row["source_url"],
        "correct_answer_captured": correct is not None,   # an answer is available (see answer_provenance for its basis)
        "answer_provenance": row["answer_provenance"] or ("platform_verified" if correct else "unresolved"),
        "answer_confidence": row["answer_confidence"],
        "has_explanation": bool(row["explanation"] or row["feedback"]),
        "progress": {
            "status": _item_status(row), "seen_count": row["seen_count"] or 0, "attempts": row["attempts"] or 0,
            "correct_count": row["correct_count"] or 0, "incorrect_count": row["incorrect_count"] or 0,
            "last_result": row["last_result"], "reviewed": bool(row["reviewed"]),
            "last_reviewed_at": row["last_reviewed_at"], "last_answered_at": row["last_answered_at"],
        },
    }
    if reveal:
        item["correct_option_ids"] = correct
        item["research"] = json.loads(row["research_json"]) if row["research_json"] else None
        item["explanation"] = row["explanation"]
        item["feedback"] = row["feedback"]
    return item


_SELECT = "SELECT i.*, p.seen_count, p.attempts, p.correct_count, p.incorrect_count, p.last_result, p.reviewed, " \
          "p.last_reviewed_at, p.last_answered_at FROM university_items i " \
          "LEFT JOIN university_progress p ON p.fingerprint = i.fingerprint"


def _where(course=None, unit=None, lesson=None, status=None, q=None, provenance=None) -> tuple[str, list[Any]]:
    clauses, params = [], []
    if course:
        clauses.append("i.course = ?"); params.append(course)
    if unit:
        clauses.append("i.unit = ?"); params.append(unit)
    if lesson:
        clauses.append("i.lesson = ?"); params.append(lesson)
    if status:
        if status not in _STATUS_SQL:
            raise ValueError(f"unknown status filter {status!r}; use one of {sorted(_STATUS_SQL)}")
        clauses.append(_STATUS_SQL[status])
    if provenance:
        if provenance == "trusted":      # answers backed by the platform or an official page
            clauses.append("i.answer_provenance IN ('platform_verified','official_source_verified','runtime_verified')")
        elif provenance in PROVENANCE:
            if provenance == "unresolved":
                clauses.append("(i.answer_provenance IS NULL OR i.answer_provenance = 'unresolved')")
            else:
                clauses.append("i.answer_provenance = ?"); params.append(provenance)
        else:
            raise ValueError(f"unknown provenance filter {provenance!r}; use 'trusted' or one of {list(PROVENANCE)}")
    if q:
        clauses.append("(i.question LIKE ? OR i.options_json LIKE ?)")
        params += [f"%{q}%", f"%{q}%"]
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def status() -> dict[str, Any]:
    if not has_data_dir() or not _collected_files():
        return {"available": False, "reason": "no_data", "items": 0, "courses": 0}
    s = sync()
    conn = _connect()
    try:
        courses = conn.execute("SELECT COUNT(DISTINCT course) FROM university_items").fetchone()[0]
    finally:
        conn.close()
    return {"available": s["items"] > 0, "reason": None if s["items"] else "no_valid_items", "items": s["items"],
            "courses": courses, "provenance": s.get("provenance", {}), "corrupt_entries": s["corrupt_entries"], "corrupt_files": s["corrupt_files"]}


def list_courses() -> list[dict[str, Any]]:
    if status()["items"] == 0:
        return []
    conn = _connect()
    try:
        rows = conn.execute(
            """
            SELECT i.course, i.unit, COALESCE(i.lesson,'') AS lesson, COUNT(*) AS total,
                   SUM(CASE WHEN COALESCE(p.attempts,0) > 0 THEN 1 ELSE 0 END) AS answered,
                   SUM(CASE WHEN COALESCE(p.reviewed,0) = 1 THEN 1 ELSE 0 END) AS reviewed
            FROM university_items i LEFT JOIN university_progress p ON p.fingerprint = i.fingerprint
            GROUP BY i.course, i.unit, COALESCE(i.lesson,'') ORDER BY i.course, i.unit, lesson
            """
        ).fetchall()
    finally:
        conn.close()
    courses: dict[str, dict[str, Any]] = {}
    for r in rows:
        c = courses.setdefault(r["course"], {"course": r["course"], "total": 0, "answered": 0, "reviewed": 0, "units": {}})
        c["total"] += r["total"]; c["answered"] += r["answered"]; c["reviewed"] += r["reviewed"]
        u = c["units"].setdefault(r["unit"], {"unit": r["unit"], "total": 0, "lessons": []})
        u["total"] += r["total"]
        if r["lesson"]:
            u["lessons"].append({"lesson": r["lesson"], "total": r["total"]})
    out = []
    for c in courses.values():
        c["units"] = list(c["units"].values())
        out.append(c)
    return out


def list_items(course=None, unit=None, lesson=None, status_filter=None, q=None, limit=200, offset=0, provenance=None) -> dict[str, Any]:
    if status()["items"] == 0:
        return {"total": 0, "items": []}
    where, params = _where(course, unit, lesson, status_filter, q, provenance)
    conn = _connect()
    try:
        total = conn.execute(f"SELECT COUNT(*) FROM university_items i LEFT JOIN university_progress p "
                             f"ON p.fingerprint = i.fingerprint{where}", params).fetchone()[0]
        rows = conn.execute(f"{_SELECT}{where} ORDER BY i.course, i.unit, i.lesson, i.first_seen, i.fingerprint "
                            f"LIMIT ? OFFSET ?", params + [max(1, min(limit, 500)), max(0, offset)]).fetchall()
    finally:
        conn.close()
    return {"total": total, "items": [_public_item(r) for r in rows]}


def _get_row(conn: sqlite3.Connection, fingerprint: str) -> sqlite3.Row | None:
    return conn.execute(f"{_SELECT} WHERE i.fingerprint = ?", (fingerprint,)).fetchone()


def _touch_seen(conn: sqlite3.Connection, fingerprint: str) -> None:
    conn.execute(
        "INSERT INTO university_progress (fingerprint, seen_count, first_seen_at) VALUES (?,1,?) "
        "ON CONFLICT(fingerprint) DO UPDATE SET seen_count = seen_count + 1", (fingerprint, _now()))


def get_item(fingerprint: str, *, count_seen: bool = True) -> dict[str, Any] | None:
    """Question detail WITHOUT the answer/explanation (those come from submit/reveal)."""
    status()
    conn = _connect()
    try:
        if _get_row(conn, fingerprint) is None:
            return None
        if count_seen:
            _touch_seen(conn, fingerprint)
            conn.commit()
        return _public_item(_get_row(conn, fingerprint))
    finally:
        conn.close()


def reveal(fingerprint: str) -> dict[str, Any] | None:
    """Explicit 'show answer' — returns correct ids/explanation/feedback if they were captured.
    Does NOT count as an attempt."""
    status()
    conn = _connect()
    try:
        row = _get_row(conn, fingerprint)
        return None if row is None else _public_item(row, reveal=True)
    finally:
        conn.close()


def submit_answer(fingerprint: str, selected: list[str]) -> dict[str, Any] | None:
    status()
    conn = _connect()
    try:
        row = _get_row(conn, fingerprint)
        if row is None:
            return None
        option_ids = {o["id"] for o in json.loads(row["options_json"])}
        selected = [str(s) for s in selected]
        if not selected or not set(selected) <= option_ids:
            raise ValueError("selected must be a non-empty list of valid option ids")
        if row["question_type"] == "single" and len(selected) != 1:
            raise ValueError("single-select question takes exactly one option")
        correct = json.loads(row["correct_json"]) if row["correct_json"] else None
        result = "unknown" if correct is None else ("correct" if set(selected) == set(correct) else "incorrect")
        now = _now()
        conn.execute(
            """
            INSERT INTO university_progress (fingerprint, seen_count, attempts, correct_count, incorrect_count,
                last_selected_json, last_result, last_answered_at, first_seen_at)
            VALUES (?,1,1,?,?,?,?,?,?)
            ON CONFLICT(fingerprint) DO UPDATE SET
                attempts = attempts + 1,
                correct_count = correct_count + excluded.correct_count,
                incorrect_count = incorrect_count + excluded.incorrect_count,
                last_selected_json = excluded.last_selected_json, last_result = excluded.last_result,
                last_answered_at = excluded.last_answered_at,
                seen_count = MAX(seen_count, 1)
            """,
            (fingerprint, 1 if result == "correct" else 0, 1 if result == "incorrect" else 0,
             json.dumps(selected), result, now, now),
        )
        conn.commit()
        item = _public_item(_get_row(conn, fingerprint), reveal=True)
        item["result"] = result
        item["selected_option_ids"] = selected
        return item
    finally:
        conn.close()


def set_reviewed(fingerprint: str, reviewed: bool) -> dict[str, Any] | None:
    status()
    conn = _connect()
    try:
        if _get_row(conn, fingerprint) is None:
            return None
        conn.execute(
            "INSERT INTO university_progress (fingerprint, seen_count, reviewed, last_reviewed_at, first_seen_at) "
            "VALUES (?,1,?,?,?) ON CONFLICT(fingerprint) DO UPDATE SET reviewed = excluded.reviewed, "
            "last_reviewed_at = excluded.last_reviewed_at",
            (fingerprint, 1 if reviewed else 0, _now() if reviewed else None, _now()))
        conn.commit()
        return _public_item(_get_row(conn, fingerprint))
    finally:
        conn.close()


def random_item(course=None, unit=None, lesson=None, status_filter=None, exclude: list[str] | None = None, provenance=None):
    if status()["items"] == 0:
        return None
    where, params = _where(course, unit, lesson, status_filter, None, provenance)
    conn = _connect()
    try:
        rows = conn.execute(f"SELECT i.fingerprint FROM university_items i LEFT JOIN university_progress p "
                            f"ON p.fingerprint = i.fingerprint{where}", params).fetchall()
    finally:
        conn.close()
    fps = [r["fingerprint"] for r in rows if r["fingerprint"] not in set(exclude or [])]
    if not fps:
        fps = [r["fingerprint"] for r in rows]  # everything excluded -> allow repeats
    return get_item(_random.choice(fps)) if fps else None


def progress_summary(course: str | None = None) -> dict[str, Any]:
    """University-only progress. Deliberately NOT wired into any Certification metric."""
    if status()["items"] == 0:
        return {"total": 0, "seen": 0, "answered": 0, "correct": 0, "incorrect": 0, "unknown_answer": 0, "reviewed": 0}
    where, params = _where(course)
    conn = _connect()
    try:
        r = conn.execute(
            f"""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN COALESCE(p.seen_count,0) > 0 THEN 1 ELSE 0 END) AS seen,
                   SUM(CASE WHEN COALESCE(p.attempts,0) > 0 THEN 1 ELSE 0 END) AS answered,
                   SUM(CASE WHEN p.last_result = 'correct' THEN 1 ELSE 0 END) AS correct,
                   SUM(CASE WHEN p.last_result = 'incorrect' THEN 1 ELSE 0 END) AS incorrect,
                   SUM(CASE WHEN p.last_result = 'unknown' THEN 1 ELSE 0 END) AS unknown_answer,
                   SUM(CASE WHEN COALESCE(p.reviewed,0) = 1 THEN 1 ELSE 0 END) AS reviewed
            FROM university_items i LEFT JOIN university_progress p ON p.fingerprint = i.fingerprint{where}
            """, params).fetchone()
    finally:
        conn.close()
    return {k: (r[k] or 0) for k in r.keys()}
