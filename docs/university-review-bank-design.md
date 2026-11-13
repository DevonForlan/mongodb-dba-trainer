# University Review Bank — Design Proposal (Prototype Round)

> **Update 2:** real data is now collected autonomously from the learner DOM (`collect`); see
> `docs/university-review-implementation.md` and `docs/mongodb-university-ui-study.md`. Section 6
> below ("blocked on browser access") is historical.
>
> **Update (University Review milestone):** the proposal below has been implemented, with
> one deliberate change: instead of a `university_review_items` table in `trainer.db`
> (Section 5), the index and progress live in a **separate** SQLite file,
> `local_data/mongodb_university/university.db`, so University data can never touch or leak
> into Certification data. See `docs/university-review-implementation.md` for the current
> architecture; Sections 5–6 here are historical.

Status (original prototype round): **data model + ingestion prototype only, no UI, no `trainer.db` integration yet.**
This document contains no MongoDB University content itself (no real question text,
no screenshots) — it only describes the shape of the system. Actual collected content
lives entirely under `local_data/mongodb_university/`, which is git-ignored and never
pushed (verified with `git check-ignore -v`, see the Safety section below).

## 1. Why this is a separate concept from the Certification Bank

The existing 200-question Certification Practice Bank (`questions/*.json` → `trainer.db`'s
`questions` table) is deliberately scoped to official MongoDB Associate DBA certification
objectives, with strict source-provenance rules (`source_type`, `verification_status`,
never claimed as an official exam question). MongoDB University course quiz content is a
*different* thing: it's the user's own personal course material, collected for personal
offline review, not vetted against certification objectives, and — critically — not
something that should ever be mixed into a bank that other people might eventually see
(this repo is public). So:

- University content is **never** written into `questions/*.json` or the `questions` table.
- University content is **never** pushed to GitHub, in any form.
- The eventual UI concept ("University Review", alongside "Random Practice" / "By Domain")
  is additive and clearly labeled, not merged into existing Practice flows.

## 2. Storage layout (all under `local_data/`, git-ignored)

```
local_data/
└── mongodb_university/
    ├── collected/
    │   ├── <course-slug>.json       # one file per course, array of question entries
    │   └── ...
    └── ui_reference/
        └── *.png                    # local-only screenshots for UI study (Part G)
```

`local_data/` is ignored as a whole directory (`.gitignore` line: `local_data/`), so any
future subdirectory added under it is automatically covered too — confirmed recursively
with `git check-ignore -v` against nested paths, including paths that don't exist yet.

## 3. Collected-question JSON schema

Each entry in a `local_data/mongodb_university/collected/<course-slug>.json` file:

```json
{
  "fingerprint": "14f88069596a6a7a",
  "course": "MongoDB Database Metrics & Monitoring",
  "unit": "Unit 3: Diagnosing Performance Issues",
  "question_type": "single",
  "question": "...",
  "options": [
    { "id": "a", "text": "...", "is_correct": true },
    { "id": "b", "text": "...", "is_correct": false }
  ],
  "selected_option_ids": ["b"],
  "correct_option_ids": ["a"],
  "explanation": "...",
  "source": "mongodb_university",
  "source_url": "https://learn.mongodb.com/...",
  "first_seen": "2026-09-21T06:58:00+00:00",
  "last_seen": "2026-09-21T06:58:00+00:00"
}
```

Field notes:

- `question_type`: `"single"` or `"multiple"` (select-all-that-apply) — matches the two
  types the user asked to support.
- `selected_option_ids` / `correct_option_ids` / `explanation` are **optional and may be
  `null`/absent**. The collector must never fabricate these — if the page hasn't revealed
  the correct answer or explanation yet (i.e. the user hasn't submitted an answer), those
  fields simply stay empty until a later visit fills them in.
- `fingerprint`, `first_seen`, `last_seen` are managed by the ingestion engine, not
  supplied by whatever extracts the raw question from the page.

## 4. Deduplication strategy

Implemented in `scripts/university_collector.py` (git-tracked — the *code* is not
sensitive, only the *data* it produces is).

- **Fingerprint** = first 16 hex chars of `sha256(course|unit|normalized_question)`,
  where `normalized_question` lowercases, Unicode-NFKC-normalizes, collapses internal
  whitespace, and strips trailing punctuation. This means the same question re-rendered
  on a later visit (possibly with trivial whitespace/punctuation differences) still maps
  to the same fingerprint, while a genuinely different question (even in the same
  course/unit) gets a different one.
- **Incremental ingestion** (`ingest_question()`):
  - New fingerprint → append a new entry, `first_seen == last_seen == now`.
  - Existing fingerprint → update in place: `last_seen` is bumped; any of
    `selected_option_ids` / `correct_option_ids` / `explanation` / `options` that is
    newly non-empty and different from what's stored gets filled in; `first_seen` is
    never touched. Returns `"updated"` if anything actually changed, `"unchanged"`
    otherwise.
  - This means: (1) visiting the same quiz twice before answering doesn't create a
    duplicate row; (2) answering it on a later visit fills in the explanation/correct
    answer on the *same* row rather than creating a second one.
- One JSON file per course (slugified filename) keeps re-reads/re-writes cheap and keeps
  a course's data reviewable as a single diffable unit locally.

Verified with a synthetic-data test suite (`tests/test_university_collector.py`, 9 tests,
all passing) — since no real MongoDB University content has been collected yet (see
Section 6), these tests use clearly-fake placeholder text to prove the add/update/dedup/
validation logic itself is correct.

## 5. Future `trainer.db` integration (not implemented this round)

If/when this graduates beyond a prototype, the plan is a table fully separate from
`questions`:

```sql
CREATE TABLE university_review_items (
    id INTEGER PRIMARY KEY,
    fingerprint TEXT NOT NULL UNIQUE,
    course TEXT NOT NULL,
    unit TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('single', 'multiple')),
    question_text TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_option_ids_json TEXT,      -- nullable: may not be known yet
    explanation TEXT,                   -- nullable
    source_url TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    imported_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

This table's *schema* is fine to commit publicly (it's structure, not content) — same
principle as `questions` table schema being public while actual proprietary exam-source
material isn't copied verbatim. The *import step* (JSON → SQLite) would be a new,
separate script (analogous to `app/db/seed.py` but reading from `local_data/` instead of
`questions/`), explicitly never wired into the existing `app/db/seed.py` idempotent-import
path that feeds the public Certification Bank.

The eventual UI concept discussed with the user:

```
Practice
├── Random Practice
├── By Domain
└── University Review        (new, this round: not built)
    ├── by Course
    ├── by Unit
    └── by Topic
```

None of this — table, migration, router, or UI — is implemented in this round, per the
explicit instruction to prototype the data model first and not touch existing Trainer
scoring/readiness/mistake/weakness logic.

## 6. Current status: reconnaissance blocked on browser-automation access

Parts B/C/D/G of this round's plan (actual DOM/UI observation of MongoDB University,
and collecting real questions from a course) require interactively reading the user's own
authenticated browser session. **No such tool is currently connected in this Claude Code
session** (`claude-in-chrome` was checked and declined; no Playwright MCP server is
configured; `WebFetch` explicitly cannot access authenticated pages). As a result:

- No real MongoDB University content has been collected — everything in Section 3/4's
  examples and the test suite is synthetic placeholder text, clearly labeled as such.
- `docs/mongodb-university-ui-study.md` could not be written yet from actual observation
  (see that file for the honest current status and options for unblocking this).

Section 3's schema and Section 4's dedup engine are believed correct and ready to receive
real data once a browser-reading path is available, but have only been exercised against
synthetic test data so far — they should be treated as **reviewed-but-unvalidated against
real MongoDB University markup** until the first real course is actually run through them.

## 7. Safety checklist for this round

- [x] `local_data/mongodb_university/` created
- [x] `local_data/` added to `.gitignore`
- [x] Verified via `git check-ignore -v` at multiple nesting depths (root file, nested
      file, and a not-yet-existing hypothetical path) — all correctly ignored
- [x] Verified via `git status --porcelain` that nothing under `local_data/` appears as
      untracked/staged
- [x] Collector code (`scripts/university_collector.py`) never fetches network content
      itself and never fabricates an answer/explanation field
- [x] No real MongoDB University content collected or stored anywhere in this round
