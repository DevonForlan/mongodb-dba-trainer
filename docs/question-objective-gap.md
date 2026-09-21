# Question → Objective Mapping (M9)

Maps each of the 20 questions currently in `questions/*.json` to an
objective in [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json).
This step **does not change any question content** — it's a pure analysis
of the current state. The machine-readable version lives in
[`curriculum/question_objective_map.json`](../curriculum/question_objective_map.json);
the two must stay consistent (enforced by a pytest check).

Judging principle: if a question's targeted objective is obvious at a
glance, mark it **High**. If a question spans two objectives, or an
objective's description doesn't precisely match what the question tests,
mark it **Medium** and note the issue. If it doesn't match anything at
all, mark it **UNMAPPED** rather than forcing a match.

## Question-by-question mapping

```text
ARCH-001  (Architecture)
→ DBA-ARCH-002  Storage engines (WiredTiger)
Confidence: High

ARCH-002  (Architecture)
→ DBA-ARCH-001  Document data model
Confidence: High

ARCH-003  (Architecture)
→ DBA-ARCH-003  BSON data types
Confidence: High

REPL-001  (Replication)
→ DBA-REPL-002  Elections & failover (the vote count needed to avoid a tied election)
Confidence: High

REPL-002  (Replication)
→ DBA-REPL-003  Read preference
Confidence: High

REPL-003  (Replication)
→ DBA-REPL-002  Elections & failover (conditions that trigger an election)
Confidence: High

REPL-004  (Replication)
→ DBA-REPL-001  Replica set member roles (the arbiter's role)
Confidence: High

SEC-001  (Security)
→ DBA-SEC-002  Authorization / RBAC
Confidence: Medium
Issue: the question actually tests the syntax of the db.createUser() command
       itself, whereas DBA-SEC-002's description is about "implementing
       RBAC" — these aren't quite the same thing. Creating a user is a
       prerequisite step for RBAC, but objectively this question is closer
       to "user management" than "role/permission design." There's
       currently no objective in the list that maps more precisely to
       "user-management commands."

SEC-002  (Security)
→ DBA-SEC-002  Authorization / RBAC (the built-in readWrite role)
Confidence: High

SEC-003  (Security)
→ DBA-SEC-001  Authentication mechanisms
Confidence: High

SEC-004  (Security)
→ DBA-SEC-003  Encryption in transit
Confidence: High

IDX-001  (Indexing)
→ DBA-IDX-001  Index type selection (multikey index)
Confidence: High

IDX-002  (Indexing)
→ DBA-IDX-002  Analyzing execution plans with explain()
Confidence: High

IDX-003  (Indexing)
→ DBA-IDX-003  Compound index field order / prefix rules
Confidence: High

BKUP-001  (Backup)
→ DBA-BKUP-001  Logical backup (mongodump/mongorestore)
Confidence: High

BKUP-002  (Backup)
→ DBA-BKUP-002  Filesystem snapshots
Confidence: High

BKUP-003  (Backup)
→ DBA-BKUP-003  Point-in-time recovery
Confidence: High

PERF-001  (Performance)
→ DBA-PERF-002  Monitoring tools (mongostat)
Confidence: High

PERF-002  (Performance)
→ DBA-IDX-002  Analyzing execution plans with explain() (COLLSCAN)
Confidence: Medium
Issue: this question straddles both "how to read explain()" (DBA-IDX-002)
       and "diagnosing performance issues" (DBA-PERF-004) — both are
       reasonable, and the explain() angle was chosen as the primary
       thread here. But this really reflects that the Indexing and
       Performance domains may already overlap in the official
       classification (see the Domain-overlap discussion in
       certification-objective-map.md).

PERF-003  (Performance)
→ DBA-PERF-004  Diagnosing common performance issues
Confidence: High
```

## Summary statistics

- Total questions: **20**
- Mapped at High confidence: **18 questions (90%)**
- Mapped at Medium confidence (issue noted): **2 questions (10%)** — SEC-001, PERF-002
- **UNMAPPED: 0 questions** — all 20 current questions can be reasonably
  mapped to at least one objective; none are a complete non-match. This
  doesn't mean question-bank coverage is complete (see
  [`certification-coverage-gap.md`](certification-coverage-gap.md)) — it
  only means the existing questions' subject matter hasn't drifted outside
  the currently known objective scope.

## Notable observations

1. **All 20 questions fall within the 6 pre-existing domains**
   (Architecture / Replication / Security / Indexing / Backup /
   Performance) — **none touch the 4 newly confirmed domains: CRUD,
   Sharding, Server Administration, or Diagnostics & Debugging.** Sharding
   in particular is the only one of these with direct evidence of being an
   official `exam_objective`, yet it has zero question coverage.
2. `DBA-PERF-001` (the only other exam_objective with direct official
   citation support, Study Guide item "3.1") also currently has **zero
   direct coverage** — PERF-002 touches on COLLSCAN, but its primary focus
   is classified under DBA-IDX-002, so it doesn't count as a direct hit on
   DBA-PERF-001.
3. Both Medium-confidence questions point to the same underlying
   structural issue: **the boundary between the Indexing and Performance
   topics in the official classification may not line up with how this
   project currently splits them** — the migration plan has a concrete
   recommendation on this point.
