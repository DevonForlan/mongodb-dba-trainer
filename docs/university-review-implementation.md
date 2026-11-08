# University Review — Implementation

University Review is a **private, local-only** review feature built from MongoDB University
quiz content the owner can see in their own logged-in account. It is deliberately separate
from Certification Practice (the 200-question bank).

```
Practice
├─ Certification Practice   (index.html, /api/quiz..., trainer.db)      — unchanged
└─ University Review        (university.html, /api/university/*, university.db)
```

## Architecture / data flow

```
logged-in Edge window (you) ──read-only──▶ scripts/university_capture.py (optional)
                                              │  extracted question dicts (whitelisted fields only)
                                              ▼
              scripts/university_collector.py  ──▶ local_data/mongodb_university/collected/<course>.json   (source of truth)
                                                              │ sync (upsert by fingerprint, only when files change)
                                                              ▼
                       app/services/university_store.py ──▶ local_data/mongodb_university/university.db
                                                              ├─ university_items     (derived index)
                                                              └─ university_progress  (University-only progress)
                                                              ▼
                       app/routers/university.py  (/api/university/*)  ──▶  app/static/university.{html,js}
```

## Storage

- `collected/<course-slug>.json` — one array per course, schema_version 2 (v1 prototype
  entries are upgraded in place on the next ingest). Fields: `fingerprint, course, unit,
  lesson, question_type (single|multiple), question, options[{id,text}], selected_option_ids,
  correct_option_ids, explanation, feedback, source, source_url, page_title, captured_via,
  first_seen, last_seen`.
- `university.db` (SQLite, `PRAGMA user_version` migrations): `university_items` (derived,
  re-synced from JSON) and `university_progress` (`seen_count, attempts, correct_count,
  incorrect_count, last_selected_json, last_result[correct|incorrect|unknown], reviewed,
  last_reviewed_at, last_answered_at, first_seen_at`). Progress is keyed by fingerprint and is
  never touched by a re-sync.
- `collector.log`, `ui_reference/` (DOM outlines/screenshots), `browser_profile/` — all local.
- `UNIVERSITY_DATA_DIR` env var overrides the data directory (used by tests / UI checks).

## Collector behaviour

- Pure ingestion: no network or browser code. Whitelist-only storage, so cookies/tokens/raw
  HTML in an input are dropped, never persisted.
- Validation: required fields, 2+ options with unique ids, `correct/selected` ids must exist,
  single-select ⇒ at most one correct id. Bad items are rejected and logged; a batch never
  aborts or corrupts the store.
- Dedup/incremental: fingerprint = sha256(course | unit | normalized question)[:16]. Re-ingest
  keeps `first_seen`, bumps `last_seen`, fills newly known fields, never overwrites a known
  value with an empty one. Idempotent (re-running adds nothing).
- Safety: atomic writes (tmp + replace), O_EXCL lock file with stale-lock recovery, corrupt
  store files are moved aside (`*.corrupt-<ts>`), logging to `collector.log`.
- CLI: `python -m scripts.university_collector ingest <file.json>` / `stats`.

## API (`/api/university`)

`GET /status` (always 200; `available`, `reason`), `GET /courses` (course → unit → lesson tree
with counts), `GET /items` (filters: `course, unit, lesson, status, q, limit, offset`),
`GET /random` (same filters + `exclude`), `GET /progress`, `GET /items/{fp}` (no answer),
`POST /items/{fp}/answer` `{selected:[ids]}` (grades only when a correct answer was captured,
otherwise `result:"unknown"`), `POST /items/{fp}/reveal` (not an attempt),
`POST /items/{fp}/reviewed` `{reviewed}`.

## UI

Tabs on the Practice page (`Certification Practice | University Review`) plus a sidebar entry.
Course/Unit/Lesson/Status/search filters, progress tiles, question list, ordered or random
review, Previous/Next, answer + explanation/feedback, "Mark as reviewed". Explicit states for:
no data, unreadable store, missing correct answer (**"Correct answer not captured"** — never
guessed), missing explanation, corrupt entries (skipped, toast). All third-party text is
rendered with `textContent` (no HTML injection). Layout is original: MongoDB University's
card hierarchy/spacing/feedback placement were only used as inspiration — no CSS/JS/logo/
asset was copied.

## Privacy / local-only boundary

`local_data/` is git-ignored as a whole (tests assert it). University questions,
explanations, screenshots, progress and the browser profile never leave the machine. The
University modules do not import the Certification DB layer (tests assert it), and tests
snapshot `trainer.db` tables to prove University activity changes nothing there. University
progress is **not** wired into readiness, mastery, mock exam, weakness, dashboard or DBA
report.

## Known limitations

- Real-data capture needs the owner to log in once in the dedicated Edge window; until the
  authenticated DOM has been inspected, there are no verified selectors and `capture` only
  reports options found (ingest from a prepared JSON file instead).
- Fingerprint ignores `lesson`; identical question text in two lessons of one unit merges.
- Corrupt-entry detection is structural; semantically wrong content is not detected.
- Single-user; no multi-process write contention beyond the lock file.

## Future improvements

University-specific metrics (explicitly separate from Certification), spaced-repetition
scheduling for "needs review", export/import of progress, selector-based `capture` once the
DOM is verified.
