# Question Provenance Audit (M11, step one)

Before adding any new questions in M11, this is an honest inventory of the
source credibility behind the existing 20 questions (the prototype
question bank created in M1). This audit is **not** re-judging whether the
questions are correct (M9's [`question-objective-gap.md`](question-objective-gap.md)
already did that objective mapping) — it answers a more basic question:
**what source was each question's content actually written from?**

## Bottom line (up front)

**All 20 existing questions are marked `PROTOTYPE_ONLY`.** These 20
questions were self-authored by the developer during M1 (when
`app/db/seed.py` was first created) — every one has `"source": "self-authored"`
in `questions/*.json`, and **none carries a verifiable link to an official
source**. The technical content has been manually reviewed and broadly
matches actual MongoDB behavior, but this audit's position is: "no cited
source" and "correct content" are two different things, and we shouldn't
treat these as "verified official questions" just because the content
happens to be roughly correct. Questions added in M11 will follow a
stricter `source_refs` + `verification_status` standard (see
[`question-source-index.md`](question-source-index.md)); these 20
existing questions are **left as-is, not rewritten** — this document just
honestly records their current state.

## Question-by-question audit

| question_id | domain | topic | objective_id | current source | source_type | verification_status | issue |
|---|---|---|---|---|---|---|---|
| ARCH-001 | Architecture | Architecture Fundamentals | DBA-ARCH-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs; the claim that WiredTiger is the default engine is correct, but no official documentation version is cited as evidence |
| ARCH-002 | Architecture | Architecture Fundamentals | DBA-ARCH-001 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| ARCH-003 | Architecture | Architecture Fundamentals | DBA-ARCH-003 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| REPL-001 | Replication | Replication | DBA-REPL-002 | self-authored | none | PROTOTYPE_ONLY | "At least 3 voting members" is industry convention, but no verbatim official documentation citation |
| REPL-002 | Replication | Replication | DBA-REPL-003 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| REPL-003 | Replication | Replication | DBA-REPL-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| REPL-004 | Replication | Replication | DBA-REPL-001 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| SEC-001 | Security | Security | DBA-SEC-002 | self-authored | none | PROTOTYPE_ONLY | Already flagged Medium confidence in M9 (the question tests command syntax, while the objective is about RBAC design) — from a provenance angle, it also has no source_refs |
| SEC-002 | Security | Security | DBA-SEC-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| SEC-003 | Security | Security | DBA-SEC-001 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| SEC-004 | Security | Security | DBA-SEC-003 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| IDX-001 | Indexing | Indexing | DBA-IDX-001 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| IDX-002 | Indexing | Indexing | DBA-IDX-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| IDX-003 | Indexing | Indexing | DBA-IDX-003 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| BKUP-001 | Backup | Backup & Restore | DBA-BKUP-001 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| BKUP-002 | Backup | Backup & Restore | DBA-BKUP-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| BKUP-003 | Backup | Backup & Restore | DBA-BKUP-003 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| PERF-001 | Performance | Performance | DBA-PERF-002 | self-authored | none | PROTOTYPE_ONLY | No source_refs |
| PERF-002 | Performance | Performance | DBA-IDX-002 | self-authored | none | PROTOTYPE_ONLY | Already flagged Medium confidence in M9 (straddles IDX-002/PERF-004) — also has no source_refs from a provenance standpoint |
| PERF-003 | Performance | Performance | DBA-PERF-004 | self-authored | none | PROTOTYPE_ONLY | No source_refs |

## Summary statistics

```text
Total audited:          20
VERIFIED_OFFICIAL:      0
VERIFIED_DOCUMENTATION: 0
NEEDS_VERIFICATION:     0
PROTOTYPE_ONLY:         20  (100%)
```

## Impact on M11

1. **These 20 questions will not be retroactively modified** — they remain
   the data source behind users' existing quiz history / mistake_book
   entries. M11 will not rewrite existing question content, following the
   backward-compatibility principle already established in M10.
2. **Every newly added question must have `source_refs`**, and
   `source_type` must be one of the official MongoDB source types
   (`official_documentation` / `official_manual` /
   `official_university_course`) — `exam_dump` / `unknown` and similar
   source types are prohibited. See the exclusion list already established
   in [`certification-sources.md`](certification-sources.md) (exam dumps,
   Quizlet, Reddit guesses, etc.).
3. The `PROTOTYPE_ONLY` status of the old 20 questions will be written into
   `curriculum/question_objective_map.json` (via a new `verification_status`
   field), so that `tests/test_question_bank.py` can validate old and new
   questions together, without requiring the old questions to have
   non-empty `source_refs` (see that test file for the exact rules).
