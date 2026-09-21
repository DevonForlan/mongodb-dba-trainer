# Certification Coverage Gap (M9 established → M10 re-verified → **M11 major update**)

Using the 31 objectives in [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json) as the baseline, this document reports objective coverage computed by cross-referencing `questions/*.json` (each question now carries its own `objective_id`) against [`curriculum/question_objective_map.json`](../curriculum/question_objective_map.json). The numbers are computed by `compute_domain_coverage()` / `compute_overall_coverage()` in `app/services/curriculum.py`, and verified by `tests/test_curriculum.py` / `tests/test_question_bank.py`.

## M11 Update Summary

M11 (Question Bank Expansion) grew the question bank from 20 to **165 questions**. All 145 newly added questions come from official MongoDB documentation (`www.mongodb.com/docs/manual/...`), each tagged with `source_refs`/`verification_status`. **Objective coverage rose from 17/31 (54.8%) in M9/M10 to 31/31 (100%)** — all 31 official objectives now have at least one question covering them, and the two confirmed `exam_objective` entries (`DBA-SHARD-001`, `DBA-PERF-001`) each have 10 questions, well above the minimum requirement of 8-12. The original 20 questions (M1 prototype, `verification_status: PROTOTYPE_ONLY`) were left unchanged and untouched, aside from having provenance fields added.

## Overview

```text
Total Questions:       165  (M1 prototype: 20 / M11 official-documentation-sourced: 145)
Official Objectives:   31
Covered Objectives:    31
Objective Coverage:    100.0%
Uncovered Objectives:  0
```

## Question Count per Objective

```text
DBA-ARCH-001    5   official_learning_path
DBA-ARCH-002    5   NEEDS_VERIFICATION
DBA-ARCH-003    4   supporting_documentation
DBA-CRUD-001    6   official_learning_path
DBA-CRUD-002    6   official_learning_path
DBA-CRUD-003    6   official_learning_path
DBA-IDX-001     5   official_learning_path
DBA-IDX-002     5   supporting_documentation
DBA-IDX-003     5   NEEDS_VERIFICATION
DBA-PERF-001   10   exam_objective          ← one of only two confirmed exam_objective entries; 0 questions as of M9/M10, brought up to 10 in M11
DBA-PERF-002    6   NEEDS_VERIFICATION
DBA-PERF-003    5   official_learning_path
DBA-PERF-004    6   NEEDS_VERIFICATION
DBA-REPL-001    5   official_learning_path
DBA-REPL-002    6   official_learning_path
DBA-REPL-003    5   supporting_documentation
DBA-REPL-004    5   supporting_documentation   ← 0 questions as of M9/M10, brought up to 5 in M11
DBA-SHARD-001  10   exam_objective          ← one of only two confirmed exam_objective entries; 0 questions as of M9/M10, brought up to 10 in M11
DBA-SHARD-002   5   NEEDS_VERIFICATION      ← 0 questions as of M9/M10
DBA-SHARD-003   5   NEEDS_VERIFICATION      ← 0 questions as of M9/M10
DBA-SEC-001     5   official_learning_path
DBA-SEC-002     6   official_learning_path
DBA-SEC-003     5   supporting_documentation
DBA-BKUP-001    4   supporting_documentation
DBA-BKUP-002    4   supporting_documentation
DBA-BKUP-003    4   supporting_documentation
DBA-ADMIN-001   5   official_learning_path  ← 0 questions as of M9/M10
DBA-ADMIN-002   4   NEEDS_VERIFICATION      ← 0 questions as of M9/M10
DBA-ADMIN-003   4   NEEDS_VERIFICATION      ← 0 questions as of M9/M10
DBA-DIAG-001    5   official_learning_path  ← 0 questions as of M9/M10
DBA-DIAG-002    4   NEEDS_VERIFICATION      ← 0 questions as of M9/M10
```

The minimum question-count requirements (M11 rule: ≥3 questions for a general objective, ≥8 for an `exam_objective`) are **all satisfied** — see `tests/test_question_bank.py::test_every_objective_has_at_least_the_minimum_questions`. No objective needs to be flagged `INSUFFICIENT_SOURCE_EVIDENCE` — all 6 newly deployed research agents reported finding sufficient official documentation for every objective they were assigned.

## Question Count per Domain

```text
Indexing & Query Performance      24   (legacy IDX-1 topic: 12 questions + new indexing-query-performance topic: 12 questions)
Monitoring & Diagnostics          24
Replication                       21
Sharding                          20
CRUD Operations & Data Modeling   18
Security                          16
Architecture                      14
Server & Cluster Administration   13
Backup                            12
Performance (legacy)               3   ← deliberately left unchanged, see note below
```

**Performance (legacy) intentionally stays at 3 questions**: the M10 design decision was that new questions should always target the newer, more granular topics (e.g. `diag-monitoring` under the Monitoring & Diagnostics domain), rather than continuing to add to the legacy `PERF-1` topic. See the "M10 Execution Results" section of [`curriculum-migration-plan.md`](curriculum-migration-plan.md) for the rationale. All 10 domains **have at least one question** (`tests/test_question_bank.py::test_every_domain_has_at_least_one_question`) — there is no case of a domain/topic existing with zero questions across the entire domain.

## Coverage by Certification Relevance Tier

```text
exam_objective:            2/2    objectives covered (100%)   — DBA-SHARD-001, DBA-PERF-001
official_learning_path:   12/12   objectives covered (100%)
supporting_documentation:  8/8    objectives covered (100%)
NEEDS_VERIFICATION:        9/9    objectives covered (100%)
```

## Provenance of the Original 20 Questions (unchanged)

The 20 questions created in M1 retain `verification_status: PROTOTYPE_ONLY` (`source_type: self-authored`, `source_refs: []`); the full audit is in [`question-provenance-audit.md`](question-provenance-audit.md). M11 did not rewrite any content of these 20 questions — it only added the four provenance fields `objective_id`/`source_type`/`source_refs`/`verification_status`.

## Sources of the 145 Newly Added Questions

All 145 questions carry `verification_status: VERIFIED_DOCUMENTATION` and `source_type: official_documentation`, with `source_refs` pointing to actual `www.mongodb.com/docs/manual/...` official documentation pages that were read. Per-objective source listings are in [`question-source-index.md`](question-source-index.md). **No exam dumps, Quizlet, Reddit, or any unknown sources were used** — this is enforced by `tests/test_question_bank.py::test_sources_are_official_mongodb_domains_only`.
