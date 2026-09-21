# Curriculum Migration Plan (M9 planning → **EXECUTED IN M10**)

> **Status: EXECUTED IN M10.** The rest of this document preserves the original M9 planning
> content as-is (a historical decision record — the rationale isn't rewritten). See the "M10
> Execution Results" section at the end of the document for what actually happened and how it
> differed from the original plan.

This document only proposes how `curriculum/topics.json` should be changed. **M9 does not
execute any large-scale migration**, because `questions/*.json`, `quiz_session_answers`,
`mistake_book`, Weakness, Dashboard, and Mock Exam all already reference the existing 6
topics — recklessly reordering `topic_id` would scramble all of these existing data
relationships.

## Current State (before migration)

`curriculum/topics.json`: 6 topics, where `category` (Domain) and `name` (Topic) currently
have a 1:1 mapping:

```
ARCH-1   Architecture      → Architecture Fundamentals
REPL-1   Replication       → Replication
SEC-1    Security          → Security
IDX-1    Indexing          → Indexing
BKUP-1   Backup            → Backup & Restore
PERF-1   Performance       → Performance
```

## 1. Which Domains Stay

All 6 are **kept exactly as they are**, with `code` and `id` unchanged: Architecture,
Replication, Security, Indexing, Backup, Performance. This investigation found no evidence
that any of these 6 categories is wrong — only that they're incomplete.

## 2. Which Domains Are Added

**3 new** Domains are added (merging the Monitoring & Diagnostics / Diagnostics & Debugging
pair — 2 of the 4 candidate new Domains originally listed in
[`certification-objective-map.md`](certification-objective-map.md) — into a single Domain;
see point 3 below for the rationale):

| New Domain | Suggested `code` | Corresponding Objectives |
|---|---|---|
| CRUD Operations & Data Modeling | `CRUD-1` | DBA-CRUD-001~003 |
| Sharding | `SHARD-1` | DBA-SHARD-001~003 |
| Server & Cluster Administration | `ADMIN-1` | DBA-ADMIN-001~003 |
| Monitoring & Diagnostics (merged) | `DIAG-1` | DBA-PERF-002/003/004 + DBA-DIAG-001/002 |

All of these use **new `topic_code` values** and are added to `curriculum/topics.json` as
`INSERT`ed (new) rows — **no existing `code` is touched**.

## 3. Which Topics Are Split or Merged

### Suggested merge: "Monitoring & Diagnostics" + "Diagnostics & Debugging" → one Domain

`certification-objective-map.md` originally listed these as two separate candidate Domains,
because at the time of that investigation it wasn't clear whether the official material
actually splits them into two. **This migration plan makes an explicit decision**: merge them
into a single Domain (`DIAG-1`), because:
- The official professional-certification page mentions only a generic "monitoring," and the
  2019 course mapping (M312) mentions only a generic "Diagnostics & Debugging" — there's no
  evidence the official material treats these as two separate top-level categories
- Splitting into two Domains with only 2-3 objectives each would fragment the curriculum too
  much, which conflicts with V1's "avoid unnecessary complexity" principle
- If a real Study Guide later confirms these are in fact distinct, **splitting back apart from
  this merged version is easier than having split incorrectly from the start and then having
  to merge** (splitting only requires adding a topic and repointing `topic_id`; merging
  requires resolving ID conflicts)

### Suggested for evaluation but not executed yet: should "Performance" split into "Query Performance" + "Monitoring"?

The existing `PERF-1 Performance` topic currently holds all of: mongostat (monitoring),
explain()/COLLSCAN (query performance), and causes of performance problems (diagnostics). The
investigation found that `DBA-PERF-001` (official reference number "3.1," related to index
performance) is semantically closer to the Indexing domain than to general "performance
monitoring."

**Two possible approaches — neither is unilaterally chosen here**:

- **Option A (conservative)**: Leave the `Performance` topic as-is; the new `DIAG-1`
  Monitoring & Diagnostics domain only absorbs the monitoring/diagnostic objectives that
  currently have no matching question at all (`DBA-PERF-002/003/004`, `DBA-DIAG-001/002`),
  leaving `DBA-PERF-001` under Indexing. **This is the plan's default recommendation** — the
  smallest change.
- **Option B (aligned with the official numbering)**: Move the COLLSCAN question
  (`PERF-002`) from the `Performance` topic to the `Indexing` topic (since it's fundamentally
  about reading explain() output); rename `Performance` to focus purely on
  monitoring/diagnostics.

**Option A is recommended**, pending validation of `DBA-PERF-001`'s true placement once the
official Study Guide content is actually available in M10 — only then decide whether to
execute Option B. Option B would require modifying an existing question's `topic_code`
(`PERF-002`), which touches an existing question's classification and should only be done
with higher confidence.

## 4. How Existing Questions Are Migrated

**No migration is needed.** This plan **does not require changing the `topic_code` of any
existing question** (under Option A). The 3-4 new Domains currently have zero questions, and
when M11 later writes new questions, it can simply use the new `topic_code` values (e.g.
`CRUD-1`, `SHARD-1`) — this has no effect on the 20 existing questions in `questions/*.json`.

If Option B (moving `PERF-002`) is later executed, the process would be:
1. Change the `topic_code` field of `PERF-002` in `questions/performance.json` from `PERF-1`
   to `IDX-1`
2. Re-run `python -m app.db.seed` (it's already an upsert, so it will find the existing
   `PERF-002` row by `question_code` and update its `topic_id`)
3. **Note**: after this change, all of `PERF-002`'s historical answer records
   (`quiz_session_answers`) and mistake-book records (`mistake_book`) still link to the same
   `question_id` (because `question_id` is the database's internal auto-increment value and
   doesn't change when `topic_id` changes), so historical answer history is not lost — but
   **previously computed Weakness / Dashboard statistics will now reflect the new topic
   classification**, meaning the "Performance accuracy" and "Indexing accuracy" numbers the
   user sees will differ from before the migration (because which questions count toward each
   numerator/denominator has changed). This should be communicated to the user before
   executing it.

## 5. How the Existing trainer.db Stays Compatible

**Fully compatible, no special handling needed.** Reasons:

- Adding Domains/Topics only **adds rows** to the `topics` table — it doesn't modify or
  delete the existing 6 rows
- Both `seed_topics()` and `seed_questions()` in `app/db/seed.py` use `ON CONFLICT DO UPDATE`
  (upsert), so re-running them is safe against existing data and won't produce duplicates
- The existing `quiz_sessions`, `quiz_session_answers`, and `mistake_book` tables all use
  `question_id`/`topic_id` (the database's internal `INTEGER PRIMARY KEY`) as foreign keys,
  not the `code` string, so adding new rows has no effect on existing rows' foreign-key
  relationships
- Weakness (`app/routers/stats.py`), Dashboard (`app/routers/dashboard.py`), and Mock Exam all
  compute results live from existing tables — a newly added Domain with no questions and no
  answer history yet will naturally show "Not Enough Data," without breaking any existing
  screen or requiring code changes

## 6. Is a Schema Migration Needed

**Not for the M9 / new-Domain stage.** The current `topics`/`questions` table structure in
`database/schema.sql` is already sufficient to hold the new Domains/Topics/questions — the
`category` column has always been free text, not a hardcoded enum.

**Possibly worth considering later (M11/M12 stage)**: if there's ever a desire to formally
track, at the database level, "which official objective this question maps to" (e.g. so that
an API like `/api/stats/topics` could query coverage by `objective_id` instead of relying on
manual comparison in markdown/JSON documents), that would require adding a nullable
`objective_id TEXT` column to the `questions` table (following the same minimal-change
"`ALTER TABLE ADD COLUMN`" pattern used in M6/M7 — no new join table would be needed, since
the current rule is "one question maps to one objective," not many-to-many). **This is within
M11/M12's planning scope; M9 does not need to make this schema change now.**

## 7. Suggested Execution Order (for M10's reference — not executed in M9)

1. First decide Option A vs. B (splitting Performance) — recommend going straight with A
   unless the actual Study Guide text is obtained to support B
2. Add topic definitions for the 3 new Domains to `curriculum/topics.json` (`CRUD-1`,
   `SHARD-1`, `ADMIN-1`, `DIAG-1` — 4 new topic_codes total)
3. Run `python -m app.db.seed`, and confirm the new topics are correctly written into
   `trainer.db` and that no field that shouldn't change on the existing 6 topics got
   overwritten
4. Use `/api/topics` and `/api/domains` to confirm the new Domains appear in the existing API
   responses, and that the existing 6 Domains' `question_count` hasn't changed
5. At this point the question bank still has 0 questions mapped to the new Domains — this is
   expected, and M11 will add questions later

---

## M10 Execution Results

Option A (not splitting Performance) was adopted as planned. Actual execution differed from
this plan in two important ways, recorded below:

### Difference 1: the new Domains don't each get just 1 topic_code — they're broken down at the granularity of `certification_objectives.json`

M10's requirements explicitly called for "no Domain should be just one big Topic" (for
example, Replication was required to be split into Replica Set Architecture / Elections &
Failover / Read-Write Semantics, etc.). This is finer-grained than this plan originally
envisioned ("4 new Domains, each with just 1 topic_code: `CRUD-1`/`SHARD-1`/`ADMIN-1`/
`DIAG-1`"), so in actual execution:

- Under the 4 new Domains, a corresponding topic was created directly for each
  `(domain, topic)` pair from `certification_objectives.json` (CRUD: 3, Sharding: 3, Server &
  Cluster Administration: 3, Monitoring & Diagnostics: 5 — 14 new topics total)
- **The existing 6 Domains were split more finely too**: `Replication` (+3: Replica Set
  Architecture / Elections & Failover / Read-Write Semantics), `Security` (+3:
  Authentication / Authorization / Encryption), `Backup` (+3: Logical / Physical /
  Point-in-Time Recovery), `Indexing` (+1: Query & Index Performance, covering the one other
  `exam_objective` gap, `DBA-PERF-001`). `Architecture` and the original `IDX-1` (Indexing's
  main topic) weren't split further, since they were already 1:1 with the topic granularity
  in `certification_objectives.json`.
- **None of the existing 6 topic_codes (`ARCH-1`/`REPL-1`/`SEC-1`/`IDX-1`/`BKUP-1`/`PERF-1`)
  were renamed, deleted, or had their questions moved** — the new, finer-grained topics were
  all added as new, empty topics (0 questions); the old topics, along with all their existing
  questions and answer history, were left completely untouched. Both live side by side under
  the same Domain (`category`). This was a deliberate design choice: the old topics represent
  "where existing questions historically happen to fall," while the new topics represent
  "where they should fall according to the official classification, once M11 writes new
  questions." See [`data-model.md`](data-model.md) for details and rationale.

Final result: **6 → 10 Domains, 6 → 30 Topics** (the 6 old topics retained + 24 new topics).

### Difference 2: stable IDs don't use codes like `CRUD-1`/`SHARD-1` — they use readable kebab-case slugs instead

Since there are more new topics than originally planned, continuing to use codes like
`SHARD-1`/`SHARD-2` wouldn't be readable enough, so semantic kebab-case `topic_id` values like
`sharding-fundamentals` and `replication-elections` were adopted instead — deliberately
distinct in style from the old topics' `ARCH-1` convention (so it's obvious at a glance
whether a topic is old or one of the new, finer-grained topics added in M10). `domain_id`
(e.g. `replication`, `sharding`) is a new JSON-only field that exists only in
`curriculum/topics.json` and is not written to SQLite (see "Difference 3" below for why).

### Difference 3: no schema migration was done at all (more conservative than this plan's "may be needed later" in section 6)

This plan originally said "if objective_id needs to be tracked at the database level, the
`questions` table may need a new column in the future." M10 determined that: coverage
computation (`compute_domain_coverage()` in `app/services/curriculum.py`) only needs the two
JSON files `curriculum/question_objective_map.json` (M9 already has the question_code →
objective_id mapping) and `certification_objectives.json` — no SQL query is needed at all.
Therefore **M10 made no changes whatsoever to `database/schema.sql`** — the `topics`/
`questions` table structure is identical to M0-M8, and certification metadata like
`objective_id`/`domain_id` lives only in `curriculum/topics.json`. The only actual change to
`database/trainer.db` was: back it up first (`database/trainer.db.bak-<timestamp>`), then
re-run `python -m app.db.seed` (a pure upsert — the existing 20 questions and existing answer
history/mistake book were completely unaffected; the `topics` table went from 6 rows to 30).
