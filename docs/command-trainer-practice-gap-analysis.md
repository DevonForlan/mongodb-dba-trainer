# Command Trainer → Practice Coverage Gap Analysis (V1.1 Practice Flow Improvement)

This document checks the knowledge points behind the current 30 Command Trainer scenarios
(`command_trainer/*.json`) to see whether any important DBA concepts among them are missing
from the current 200-question Certification Practice Bank. **The goal is not to mechanically
port Command Trainer content into Practice** — it's to find the genuine gaps, and add
questions only for those gaps.

## Category Definitions

- **A — Already Covered in Practice**: an equivalent or deeper question already exists in the
  Practice bank testing the same concept; nothing to add.
- **B — Missing + Certification Relevant**: not currently covered in Practice, and within
  scope of one of the existing 31 certification objectives; worth adding.
- **C — Practical DBA Only**: belongs only in Command Trainer / Labs / Incidents; outside
  certification scope (e.g. Ops Manager–specific operations).
- **D — Duplicate / Low Value**: technically "not" covered verbatim, but either too similar
  to an existing question (a mechanical variant within the same command family) or too
  trivial on its own (a purely read-only listing command) that adding a dedicated question
  isn't worth the marginal value.

## Method

For each scenario, we first looked at its `category`/`command_type`/`key_parameters` to
identify the core concept, then cross-checked it against the existing 200 questions using a
combination of keyword matching and manual review, to confirm whether Practice already tests
the same judgment point — not just whether the literal command text matches, but whether "what
judgment is this question actually testing" is the same.

## Classification of All 30 Scenarios

| Scenario ID | Category | Concept | Practice Coverage | Certification Relevance | Classification | Mapped Objective | Recommended Action |
|---|---|---|---|---|---|---|---|
| CMD-REPL-001 | Replica Set | Using `rs.status()` to determine Primary/Secondary/health | No matching question (existing questions test election/priority, not basic monitoring-command recognition) | Yes (related to DBA-REPL-002 monitoring/failover) | **B** | DBA-REPL-002 | Folded into new question REPL-022 (merged with CMD-REPL-002) |
| CMD-REPL-002 | Replica Set | Interpreting `health:0` in `rs.status()` as "cannot connect" | No matching question | Yes | **B** | DBA-REPL-002 | Add **REPL-022** |
| CMD-REPL-003 | Replica Set | `rs.stepDown()` for safely demoting Primary before maintenance | REPL-010 (`rs.stepDown(120)` + `secondaryCatchUpPeriodSecs` scenario, covers this more deeply) | Yes | **A** | DBA-REPL-002 | No addition |
| CMD-REPL-004 | Replica Set | `rs.reconfig()` to raise a member's priority | REPL-003/006/007 already test the priority concept | Yes | **A** | DBA-REPL-001/002 | No addition |
| CMD-REPL-005 | Replica Set | Interpreting lag seconds from `rs.printSecondaryReplicationInfo()` | DIAG-021 (growing replication lag scenario, includes `rs.printSecondaryReplicationInfo()`) | Yes | **A** | DBA-DIAG-002 | No addition |
| CMD-SRV-001 | Server | `db.serverStatus()` to check connections/memory/uptime | DIAG-003/DIAG-004 already test serverStatus connection-related fields | Yes | **A** | DBA-PERF-002 | No addition |
| CMD-SRV-002 | Server | `db.currentOp({secs_running:{$gte:30}})` to find long-running queries | DIAG-017 is a full match | Yes | **A** | DBA-DIAG-001 | No addition |
| CMD-SRV-003 | Server | `db.killOp(opid)` to terminate an operation | DIAG-018 is a full match | Yes | **A** | DBA-DIAG-001 | No addition |
| CMD-SRV-004 | Server | `db.adminCommand({getParameter:'*'})` to inspect server parameters | No matching question | Yes (DBA-ADMIN-002 configuration management) | **B** | DBA-ADMIN-002 | Add **ADMIN-021** |
| CMD-SRV-005 | Server | Interpreting the `connections` field in `serverStatus()` (headroom judgment) | DIAG-004 already tests interpreting `connections.available` approaching zero | Yes | **A** | DBA-PERF-002 | No addition |
| CMD-DIAG-001 | Diagnostics | `db.orders.stats()` for document count/storage size/index size | No matching question (the `.stats()` command itself has never been tested) | Yes | **B** | DBA-PERF-002 | Folded into new question DIAG-025 |
| CMD-DIAG-002 | Diagnostics | Interpreting `.stats()` output snippets (index size proportion) | No matching question | Yes | **B** | DBA-PERF-002 | Add **DIAG-025** |
| CMD-DIAG-003 | Diagnostics | `rs.printReplicationInfo()` to inspect the oplog window | BKUP-010/BKUP-020 already test the oplog-window concept in depth from a PITR/RPO angle | Yes | **A** | DBA-BKUP-003 | No addition |
| CMD-DIAG-004 | Diagnostics | `db.stats()` (whole-database-level) statistics | No matching question | Yes | **B** | DBA-DIAG-001 | Add **DIAG-026** |
| CMD-DIAG-005 | Diagnostics | Interpreting a widening `optimeDate` gap in `rs.status()` as serious lag | Overlaps with the DIAG-021 scenario (growing replication lag, root-cause analysis) | Yes | **A** | DBA-DIAG-002 | No addition |
| CMD-USER-001 | Users & Roles | `db.createUser()` to create a read-only user | SEC-001 is a full match ("which command creates a new user") | Yes | **A** | DBA-SEC-002 | No addition |
| CMD-USER-002 | Users & Roles | `db.grantRolesToUser()` to add roles without recreating the account | SEC-002/SEC-010 test the role concept, but not the "add-on vs. recreate" operational judgment | Yes | **B** | DBA-SEC-002 | Folded into new question SEC-020 (merged with CMD-USER-004) |
| CMD-USER-003 | Users & Roles | `db.getUsers()` to audit users/role assignments | No matching question | Yes | **B** | DBA-SEC-002 | Add **SEC-021** |
| CMD-USER-004 | Users & Roles | `db.revokeRolesFromUser()` to revoke a role while keeping the account | No matching question (no SEC question tests the revoke operation) | Yes | **B** | DBA-SEC-002 | Add **SEC-020** |
| CMD-USER-005 | Users & Roles | Interpreting `db.getUsers()` output where roles are scoped to different databases | SEC-010 tests "role stacking takes the most permissive" (a different mechanism in the same scenario), not "roles independently scoped per database" | Yes | **B** | DBA-SEC-002 | Add **SEC-022** |
| CMD-IDX-001 | Index & Query | `db.orders.getIndexes()` to list existing indexes | No matching question, but it's a purely read-only listing command with very little judgment behind it | Yes (but low marginal value) | **D** | DBA-IDX-001 | No addition (too trivial; IDX-025/026 already cover the adjacent create/drop-index judgments) |
| CMD-IDX-002 | Index & Query | `db.orders.createIndex({customerId:1})` as a remedy for a slow query | IDX-004/008/010/015-017/024/PERF-002 all "diagnose" slow queries (reading explain output), but no question tests "what to do after diagnosis" | Yes | **B** | DBA-PERF-001 | Add **IDX-025** |
| CMD-IDX-003 | Index & Query | Difference between `dropIndex(name)` and `dropIndexes()` | No matching question (existing questions all test creating indexes/reading query plans, none test the risk difference of removing indexes) | Yes | **B** | DBA-IDX-001 | Add **IDX-026** |
| CMD-IDX-004 | Index & Query | Using `explain('executionStats')` to distinguish IXSCAN from COLLSCAN | Heavily overlaps with IDX-008/010/016/017/024 and PERF-002 — one of the most thoroughly covered concepts in the bank | Yes | **A** | DBA-PERF-001 | No addition |
| CMD-IDX-005 | Index & Query | Interpreting `winningPlan` as `COLLSCAN` | IDX-008 and PERF-002 are full matches | Yes | **A** | DBA-IDX-002 | No addition |
| CMD-BAK-001 | Backup | `mongodump --db --out` for a full database backup | BKUP-001 is a full match ("which tool performs a logical backup") | Yes | **A** | DBA-BKUP-001 | No addition |
| CMD-BAK-002 | Backup | `mongodump --collection=orders` to back up a single collection only | No question tests the `--collection` flag itself, but the BKUP bank already densely tests other mongodump flags (`--oplog`/`--excludeCollection`/`--gzip`) | Yes (but a mechanical variant within the same command family) | **D** | DBA-BKUP-001 | No addition (too similar to the existing mongodump flag question series; low marginal value) |
| CMD-BAK-003 | Backup | `mongorestore --nsFrom/--nsTo` to restore into a different database for verification | BKUP-006 is a full match ("select all that apply" testing `--nsFrom/--nsTo/--nsInclude`) | Yes | **A** | DBA-BKUP-001 | No addition |
| CMD-BAK-004 | Backup | `countDocuments({})` to verify document count after a restore | No matching question (existing BKUP questions all test the backup/restore commands themselves, none test "how to verify after a restore") | Yes | **B** | DBA-BKUP-001 | Add **BKUP-022** |
| CMD-BAK-005 | Backup | Interpreting an `E11000 duplicate key` restore error | BKUP-015 is a full match (almost the identical scenario: forgetting `--drop` causes E11000) | Yes | **A** | DBA-BKUP-001 | No addition |

## Classification Summary

| Category | Count | Scenario IDs |
|---|---|---|
| A — Already Covered | 15 | REPL-003/004/005, SRV-001/002/003/005, DIAG-003/005, USER-001, IDX-004/005, BAK-001/003/005 |
| B — Missing + Certification Relevant | 13 | REPL-001/002, SRV-004, DIAG-001/002/004, USER-002/003/004/005, IDX-002/003, BAK-004 |
| C — Practical DBA Only | 0 | (None — the 30 Command Trainer scenarios were already deliberately curated as certification-aligned content when M16A was built, unlike the raw original course material, which does include Ops Manager–specific operations. That's why there's no category C here, and this fact is itself worth recording.) |
| D — Duplicate / Low Value | 2 | IDX-001 (`getIndexes()` is a pure listing command, too trivial), BAK-002 (`mongodump --collection` is too similar to the existing mongodump-flag question series) |

## From 13 Category-B Gaps → 10 New Questions

Following the principle of "don't mechanically port everything over, only patch genuine gaps,
and merge closely related concepts into a single question," the 13 category-B scenarios were
consolidated into **10 new Practice questions** (see the
[list of new questions below](#10-new-practice-questions) and `docs/milestones.md` for
details):

| New Question | Scenarios Covered | Notes |
|---|---|---|
| REPL-022 | CMD-REPL-001 + CMD-REPL-002 | Both are the same skill — "using/interpreting `rs.status()` to judge health" — merged into one scenario question |
| ADMIN-021 | CMD-SRV-004 | Standalone question |
| DIAG-025 | CMD-DIAG-001 + CMD-DIAG-002 | Recognizing the collection-level `.stats()` command and interpreting its output, merged into one question |
| DIAG-026 | CMD-DIAG-004 | Database-level `db.stats()` is a different scope from the collection level, so it's a standalone question |
| SEC-020 | CMD-USER-002 + CMD-USER-004 | Grant/revoke are two sides of the same "modify an existing user's roles" skill, merged into one question (select all) |
| SEC-021 | CMD-USER-003 | Standalone question |
| SEC-022 | CMD-USER-005 | Standalone question (a different scenario from SEC-010's "role stacking," worth keeping separate) |
| IDX-025 | CMD-IDX-002 | Standalone question (existing questions only test diagnosis; this one adds "the remedial action") |
| IDX-026 | CMD-IDX-003 | Standalone question (`dropIndex` vs `dropIndexes` is an independent risk judgment) |
| BKUP-022 | CMD-BAK-004 | Standalone question (verification after a restore is a different angle from the existing mongorestore command questions) |

## 10 New Practice Questions

The full question content (stem, options, correct answer, explanation, source) has been
written directly into the corresponding `questions/*.json` files, with matching entries added
to `curriculum/question_objective_map.json`. All new questions:

- Have English stems and English options (`explanation`/`wrong_answer_explanations` remain in
  Chinese)
- Map to existing Domains/Topics/Objectives — no fabricated objective was added
- Use `source_type: official_documentation` and `verification_status:
  VERIFIED_DOCUMENTATION`, with `source_refs` pointing to the corresponding MongoDB Manual
  pages (all are stable, standard commands documented officially — none of them rely on an
  actual exam question or exam dump)
- Were checked for keyword overlap against the existing 200 questions (including each other),
  with no genuine conceptual duplication found

| New Question ID | Domain | Topic | Objective | Concept |
|---|---|---|---|---|
| REPL-022 | Replication | Elections & Failover | DBA-REPL-002 | Interpreting `health:0` in `rs.status()` as "cannot connect" |
| ADMIN-021 | Server & Cluster Administration | Process & Configuration Management | DBA-ADMIN-002 | `db.adminCommand({getParameter:'*'})` to inspect server parameters |
| DIAG-025 | Monitoring & Diagnostics | Monitoring | DBA-PERF-002 | Interpreting collection `.stats()` output (index size proportion) |
| DIAG-026 | Monitoring & Diagnostics | Diagnostic Commands | DBA-DIAG-001 | `db.stats()` database-level statistics vs. the collection level |
| SEC-020 | Security | Authorization | DBA-SEC-002 | `grantRolesToUser`/`revokeRolesFromUser` to add/revoke roles (without recreating the account) |
| SEC-021 | Security | Authorization | DBA-SEC-002 | `db.getUsers()` to audit users/role assignments |
| SEC-022 | Security | Authorization | DBA-SEC-002 | Roles independently scoped to different databases (per-db scoping) |
| IDX-025 | Indexing & Query Performance | Query & Index Performance | DBA-PERF-001 | `createIndex` as the remedy for a slow query with no index |
| IDX-026 | Indexing & Query Performance | Indexing | DBA-IDX-001 | Risk difference between `dropIndex(name)` and `dropIndexes()` |
| BKUP-022 | Backup & Restore | Logical Backup | DBA-BKUP-001 | `countDocuments({})` to verify document count after a restore |

## Current State of Command Trainer

This analysis confirms that the content of Command Trainer's current 30 scenarios is fine as
is (it was already certification-aligned when M16A was built, and needs no changes) — it's
just that 13 of the skills it covers didn't yet have a corresponding question in the Practice
certification bank. That gap has now been closed with the 10 new questions above; Command
Trainer itself stays as-is — nothing removed, nothing changed, and no further UI/feature
investment (see the V1.1 Practice Flow Improvement section of `docs/milestones.md` and the
Command Trainer status note in the README).
