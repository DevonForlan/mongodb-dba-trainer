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

## Autonomous collection (`university_capture collect`)

`python -m scripts.university_capture collect [--course <substr>] [--force]` attaches to the
dedicated, user-logged-in Edge window (CDP, 127.0.0.1:9223) and, without any user navigation:

1. reads the Dashboard and inventories enrolled learning paths and courses;
2. opens each enrolled course, lists sidebar links and selects quiz pages (`.../practice`,
   `quiz`, `knowledge-check`); labs and the graded Skill Check are skipped;
3. on a quiz page that already has submitted results, clicks `Review All Question Results`
   (read-only) and reads each question via the quiz-internal `Next`;
4. converts with `parse_question` (pure, tested) and ingests via `ingest_batch`.

Rules: never answers, retakes, enrolls, reads cookies/tokens or request bodies; stops with exit
code 3 if human verification appears; a failing course/page is logged and skipped.
Resume/idempotency: `collect_state.json` (page -> status) skips finished pages; `--force`
re-reads them and the collector reports `unchanged`. Inventory is written to `inventory.json`.
Correct answers are set only when the site's per-option feedback judged **every** option.
`learning_path` was added to the collector whitelist (schema stays v2).

Real-data result (2026-11-13): 2 enrolled courses, 5 quiz pages (4 quizzes + 1 lab), 8 questions,
8/8 with correct answer, explanation and feedback; re-run: 0 added, forced re-run: 8 unchanged.

### Coverage policy (Issue #3 update): unattempted quizzes are in scope

Answered state is **not** a prerequisite. On a quiz page without submitted results the collector
looks for a plain `Start/Begin/Take quiz` control (never `Retake Quiz`), opens it, and reads the
question and options if rendered. It never selects an option, submits, or retakes; if `Next` is
disabled (needs an answer) it stops and keeps what was readable. Such items are stored with
`correct_option_ids = null`, `explanation/feedback = null` and `captured_via = dom-quiz-unanswered`
(UI shows "Correct answer not captured"). Scored external assessments (Skill Check, exams) are only
listed under `scored_assessments` in `inventory.json` as `discovered-but-not-collected`.

**Observed limits (2026-11-13):** the un-enrolled DBA courses (about 12) only have public marketing pages
(`/courses/<slug>`) that expose no Start/Enroll control for this session and no learner view, so they
are not accessible by normal navigation without an enrollment action, which was not taken. All
quiz pages in the two enrolled courses were already answered, so no unattempted quiz was available to
exercise the "Start" path against the real site; that path is covered by unit tests only.

### Enrollment + full DBA path traversal (2026-11-13, authorized)

`python -m scripts.university_capture enroll` clicks the normal free **Register Now** on each course card of the
DBA learning path (never exam/checkout/paid items; stops on payment or human verification) and records the result in
`inventory-enroll.json`. `collect` then builds its course list from the Dashboard **and** the DBA learning-path page
(learner URL by slug), visits every non-assessment learner page (video/code-summary/lab/Learn/Conclusion pages are
skipped, `Skill Check`/exam pages are only listed) and reads questions from the DOM.

Observed result: 11 free DBA courses enrolled by the tool (14 courses scanned in total incl. the 2 already enrolled).
Only *MongoDB and the Document Model* has lesson quizzes (4 quizzes, 10 questions, all with answer key and
explanation). The 11 newly enrolled "skill" courses consist of video, code-summary and lab pages plus one scored
**Skill Check** each; the 13 Skill Checks were discovered but not started (they are scored assessments).
So there were no unattempted non-scored quizzes to open; the `Start` path remains unit-tested only.

## Privacy / local-only boundary

`local_data/` is git-ignored as a whole (tests assert it). University questions,
explanations, screenshots, progress and the browser profile never leave the machine. The
University modules do not import the Certification DB layer (tests assert it), and tests
snapshot `trainer.db` tables to prove University activity changes nothing there. University
progress is **not** wired into readiness, mastery, mock exam, weakness, dashboard or DBA
report.

## Known limitations

- Real-data capture needs the owner to log in once in the dedicated Edge window. Only quizzes the
  learner already submitted are readable; the generic `capture` command is superseded by `collect`.
- Un-enrolled courses of the learning path were not accessed, so volume is small (8 questions).
- Fingerprint ignores `lesson`; identical question text in two lessons of one unit merges.
- Corrupt-entry detection is structural; semantically wrong content is not detected.
- Single-user; no multi-process write contention beyond the lock file.

## Future improvements

University-specific metrics (explicitly separate from Certification), spaced-repetition
scheduling for "needs review", export/import of progress, selector-based `capture` once the
DOM is verified.
