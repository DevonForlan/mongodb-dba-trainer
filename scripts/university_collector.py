"""Ingestion / dedup engine for the local-only MongoDB University Review Bank.

Safety boundaries (details: docs/university-review-bank-design.md,
docs/university-review-implementation.md):

- This module NEVER fetches anything and contains no browser/network code. It only
  ingests question dicts already extracted from pages the user was legitimately
  viewing in their own logged-in session (see scripts/university_capture.py for the
  optional capture helper, which is a separate, explicit, user-driven step).
- Only a fixed whitelist of fields is ever stored (see `_build_entry`). Anything else
  in the input (cookies, headers, tokens, raw HTML ...) is dropped, so credentials
  cannot end up in the store even if a capture step accidentally included them.
- It never fabricates a correct answer / explanation / feedback. Unknown stays None.
- Output lives only under `local_data/mongodb_university/` (git-ignored). It never
  touches `trainer.db` or `questions/*.json` (the 200-question Certification Bank).

Storage: one JSON file per course under `collected/` (schema_version 2; v1 entries
from the prototype load fine). Writes are atomic (tmp + replace) and serialized with
a lock file. A corrupt store file is moved aside (`*.corrupt-<ts>`), never deleted.

Dedup: fingerprint = sha256(course | unit | normalized question)[:16]. Re-ingesting
updates in place: `first_seen` kept, `last_seen` bumped, newly known fields filled in,
known non-empty values never overwritten by empty ones. Ingestion is idempotent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sys
import time
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 2
LOCAL_DATA_ROOT = Path(os.environ.get("UNIVERSITY_DATA_DIR") or Path(__file__).resolve().parent.parent / "local_data" / "mongodb_university")
COLLECTED_DIR = LOCAL_DATA_ROOT / "collected"

VALID_QUESTION_TYPES = {"single", "multiple"}
_MAX_TEXT = 20000

log = logging.getLogger("university_collector")


def _log_file() -> Path:
    return LOCAL_DATA_ROOT / "collector.log"


def _ensure_logging() -> None:
    """Attach a file handler under local_data (lazily, so importing has no side effects)."""
    target = str(_log_file())
    for h in log.handlers:
        if getattr(h, "_uni_target", None) == target:
            return
    for h in list(log.handlers):
        if getattr(h, "_uni_target", None):
            log.removeHandler(h)
    try:
        _log_file().parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(target, encoding="utf-8")
        fh._uni_target = target  # type: ignore[attr-defined]
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(fh)
        log.setLevel(logging.INFO)
    except OSError:
        pass  # logging must never break ingestion


# ----------------------------------------------------------------------------- helpers
def _slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "untitled"


def normalize_question_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[.?!,:;]+$", "", text)
    return text


def compute_fingerprint(course: str, unit: str, question: str) -> str:
    key = "|".join([course.strip().lower(), unit.strip().lower(), normalize_question_text(question)])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def _clean_text(value: Any, limit: int = _MAX_TEXT) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    value = value.replace("\r\n", "\n").strip()
    return value[:limit] if value else None


def _clean_id_list(value: Any) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, (str, int)):
        value = [value]
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"option id list must be a list, got {type(value).__name__}")
    ids = [str(v).strip() for v in value if str(v).strip()]
    return ids or None


@dataclass
class IngestResult:
    action: str  # "added" | "updated" | "unchanged"
    fingerprint: str
    entry: dict[str, Any]


@dataclass
class BatchResult:
    added: int = 0
    updated: int = 0
    unchanged: int = 0
    rejected: int = 0
    errors: list[str] | None = None

    def __post_init__(self) -> None:
        if self.errors is None:
            self.errors = []

    def as_dict(self) -> dict[str, Any]:
        return {"added": self.added, "updated": self.updated, "unchanged": self.unchanged,
                "rejected": self.rejected, "errors": self.errors}


# ----------------------------------------------------------------------------- validation
def validate_raw_question(raw: Any) -> dict[str, Any]:
    """Validate + normalize one raw question dict. Raises ValueError on bad input.
    Returns a clean dict containing ONLY whitelisted fields."""
    if not isinstance(raw, dict):
        raise ValueError(f"question must be an object, got {type(raw).__name__}")
    course = _clean_text(raw.get("course"), 300)
    unit = _clean_text(raw.get("unit"), 300)
    question = _clean_text(raw.get("question"))
    source_url = _clean_text(raw.get("source_url") or raw.get("page_url"), 2000)
    missing = [k for k, v in (("course", course), ("unit", unit), ("question", question), ("source_url", source_url)) if not v]
    qtype = raw.get("question_type")
    if not qtype:
        missing.append("question_type")
    if missing:
        raise ValueError(f"collected question is missing required field(s): {missing}")
    if qtype not in VALID_QUESTION_TYPES:
        raise ValueError(f"question_type must be one of {sorted(VALID_QUESTION_TYPES)}, got {qtype!r}")
    opts_in = raw.get("options")
    if not isinstance(opts_in, list) or len(opts_in) < 2:
        raise ValueError("options must be a list with at least 2 entries")
    options: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for opt in opts_in:
        if not isinstance(opt, dict) or opt.get("id") in (None, "") or not _clean_text(opt.get("text")):
            raise ValueError(f"each option needs non-empty 'id' and 'text': {opt!r}")
        oid = str(opt["id"]).strip()
        if oid in seen_ids:
            raise ValueError(f"duplicate option id {oid!r}")
        seen_ids.add(oid)
        options.append({"id": oid, "text": _clean_text(opt["text"])})
    selected = _clean_id_list(raw.get("selected_option_ids"))
    correct = _clean_id_list(raw.get("correct_option_ids"))
    for label, ids in (("selected_option_ids", selected), ("correct_option_ids", correct)):
        if ids and not set(ids) <= seen_ids:
            raise ValueError(f"{label} {ids} reference unknown option ids {sorted(set(ids) - seen_ids)}")
    if qtype == "single" and correct and len(correct) > 1:
        raise ValueError("single-select question cannot have more than one correct option")
    return {
        "course": course, "unit": unit, "lesson": _clean_text(raw.get("lesson"), 300),
        "learning_path": _clean_text(raw.get("learning_path"), 300),
        "question_type": qtype, "question": question, "options": options,
        "selected_option_ids": selected, "correct_option_ids": correct,
        "explanation": _clean_text(raw.get("explanation")), "feedback": _clean_text(raw.get("feedback")),
        "source_url": source_url, "page_title": _clean_text(raw.get("page_title"), 300),
        "captured_via": _clean_text(raw.get("captured_via"), 60),
    }


# ----------------------------------------------------------------------------- store io
def _course_store_path(course: str) -> Path:
    return COLLECTED_DIR / f"{_slugify(course)}.json"


@contextmanager
def _store_lock(timeout: float = 15.0):
    """Cross-process mutual exclusion via an O_EXCL lock file (stale locks > 60s are broken)."""
    COLLECTED_DIR.mkdir(parents=True, exist_ok=True)
    lock = COLLECTED_DIR / ".store.lock"
    deadline = time.time() + timeout
    while True:
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 60:
                    lock.unlink()
                    continue
            except OSError:
                pass
            if time.time() > deadline:
                raise TimeoutError("university store is locked by another process")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


def _load_course_store(course: str) -> list[dict[str, Any]]:
    path = _course_store_path(course)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("store root must be a list")
        return [e for e in data if isinstance(e, dict) and e.get("fingerprint")]
    except (ValueError, OSError) as exc:  # JSONDecodeError is a ValueError
        aside = path.with_name(f"{path.name}.corrupt-{int(time.time())}")
        try:
            path.replace(aside)
        except OSError:
            pass
        _ensure_logging()
        log.error("corrupt store %s moved to %s: %s", path.name, aside.name, exc)
        return []


def _save_course_store(course: str, entries: list[dict[str, Any]]) -> None:
    COLLECTED_DIR.mkdir(parents=True, exist_ok=True)
    path = _course_store_path(course)
    tmp = path.with_name(f"{path.name}.tmp{os.getpid()}")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _build_entry(clean: dict[str, Any], fingerprint: str, now_iso: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "fingerprint": fingerprint,
        "course": clean["course"], "unit": clean["unit"], "lesson": clean["lesson"],
        "learning_path": clean.get("learning_path"),
        "question_type": clean["question_type"], "question": clean["question"],
        "options": clean["options"],
        "selected_option_ids": clean["selected_option_ids"],
        "correct_option_ids": clean["correct_option_ids"],
        "explanation": clean["explanation"], "feedback": clean["feedback"],
        "source": "mongodb_university",
        "source_url": clean["source_url"], "page_title": clean["page_title"],
        "captured_via": clean["captured_via"],
        "first_seen": now_iso, "last_seen": now_iso,
    }


_FILLABLE = ("lesson", "learning_path", "selected_option_ids", "correct_option_ids", "explanation", "feedback",
             "page_title", "captured_via", "options")


def _apply(entries: list[dict[str, Any]], raw: Any, now_iso: str) -> IngestResult:
    clean = validate_raw_question(raw)
    fp = compute_fingerprint(clean["course"], clean["unit"], clean["question"])
    idx = next((i for i, e in enumerate(entries) if e["fingerprint"] == fp), None)
    if idx is None:
        entry = _build_entry(clean, fp, now_iso)
        entries.append(entry)
        return IngestResult("added", fp, entry)
    entry = entries[idx]
    changed = False
    for key in _FILLABLE:
        new_value = clean.get(key)
        if new_value and new_value != entry.get(key):
            entry[key] = new_value
            changed = True
    if entry.get("schema_version") != SCHEMA_VERSION:
        entry["schema_version"] = SCHEMA_VERSION
        for k in ("lesson", "feedback", "page_title", "captured_via"):
            entry.setdefault(k, None)
        changed = True
    entry["last_seen"] = now_iso
    return IngestResult("updated" if changed else "unchanged", fp, entry)


# ----------------------------------------------------------------------------- public API
def ingest_question(raw: dict[str, Any], *, now: datetime | None = None) -> IngestResult:
    """Ingest one already-extracted question dict. Raises ValueError if invalid."""
    now_iso = (now or datetime.now(timezone.utc)).isoformat()
    clean = validate_raw_question(raw)  # fail before touching the store
    with _store_lock():
        entries = _load_course_store(clean["course"])
        result = _apply(entries, clean, now_iso)
        _save_course_store(clean["course"], entries)
    return result


def ingest_batch(items: Iterable[Any], *, now: datetime | None = None) -> BatchResult:
    """Ingest many raw questions. Invalid items are rejected + logged, never abort the
    batch and never corrupt the store. Idempotent: running it twice adds nothing."""
    _ensure_logging()
    now_iso = (now or datetime.now(timezone.utc)).isoformat()
    res = BatchResult()
    by_course: dict[str, list[dict[str, Any]]] = {}
    with _store_lock():
        for i, raw in enumerate(items):
            try:
                clean = validate_raw_question(raw)
                if clean["course"] not in by_course:
                    by_course[clean["course"]] = _load_course_store(clean["course"])
                r = _apply(by_course[clean["course"]], clean, now_iso)
                setattr(res, r.action, getattr(res, r.action) + 1)
            except ValueError as exc:
                res.rejected += 1
                res.errors.append(f"item {i}: {exc}")  # type: ignore[union-attr]
                log.warning("rejected item %s: %s", i, exc)
        for course, entries in by_course.items():
            _save_course_store(course, entries)
    log.info("batch: %s", res.as_dict())
    return res


def ingest_file(path: Path) -> BatchResult:
    """Ingest a JSON file holding one question object or a list of them."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        _ensure_logging()
        log.error("cannot read %s: %s", path, exc)
        return BatchResult(rejected=1, errors=[f"cannot read input file: {exc}"])
    if isinstance(data, dict):
        data = data.get("questions", [data])
    if not isinstance(data, list):
        return BatchResult(rejected=1, errors=["input must be an object or a list of objects"])
    return ingest_batch(data)


def load_all_collected() -> dict[str, list[dict[str, Any]]]:
    """Everything collected so far, keyed by course-slug (corrupt files are skipped)."""
    if not COLLECTED_DIR.exists():
        return {}
    result = {}
    for path in sorted(COLLECTED_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                result[path.stem] = [e for e in data if isinstance(e, dict)]
        except (ValueError, OSError):
            continue
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Local-only MongoDB University review bank collector")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_in = sub.add_parser("ingest", help="ingest a JSON file of extracted questions")
    p_in.add_argument("file")
    sub.add_parser("stats", help="count collected questions per course")
    args = ap.parse_args(argv)
    if args.cmd == "ingest":
        r = ingest_file(Path(args.file))
        print(json.dumps(r.as_dict(), ensure_ascii=False))
        return 0 if r.rejected == 0 else 1
    allc = load_all_collected()
    print(json.dumps({k: len(v) for k, v in allc.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
