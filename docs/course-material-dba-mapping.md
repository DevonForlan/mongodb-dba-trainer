# Course Material DBA Relevance Classification & Objective Mapping (V1.1 Phase C/D/G)

Based on the inventory results in
[`course-material-dba-inventory.md`](course-material-dba-inventory.md), each course module is
classified A/B/C/D, mapped to the existing 31 objectives, and annotated for source
reliability. **Classification principle: content isn't judged DBA-relevant just because it's
about MongoDB** — material like DA610/DA640/DEV500/DS110, which is clearly Developer/Analyst/
Search-focused, is classified C/D even though it's technically highly related to MongoDB, and
is not used to expand the DBA certification question bank.

## Category Definitions (carried over from the original request)

- **A — Certification DBA Relevant**: reasonably and directly connected to one of the
  existing 31 objectives
- **B — Practical DBA Relevant**: not necessarily a certification objective, but has clear
  value for practical DBA work (monitoring/troubleshooting/security/backup/replication/
  performance/operations)
- **C — MongoDB General Knowledge**: related to MongoDB, but shouldn't be folded directly
  into the DBA certification question bank
- **D — Non-DBA / Developer-Focused**: leans toward application-developer/driver usage/
  application coding, with no direct relevance to this DBA Trainer's goals

## Classification Summary

| Course/File | Classification | Rationale |
|---|---|---|
| MDB100 (all 4 modules) | **A** | Introduction/Storage-Retrieval/Security map directly to the ARCH/CRUD/SEC objectives; the content is core DBA knowledge, not development-framework or application-oriented |
| MDB200 (all 4 modules except 04) | **A** | Indexes/Optimization/Monitoring/Profiling map directly to IDX/PERF/DIAG objectives |
| MDB200-04 (Atlas Search/Vector Search) | **C** | Atlas-specific search features, outside the scope of the existing 31 objectives — general MongoDB knowledge rather than DBA certification core content |
| MDB300 (all 5 modules) | **A** | Replication/Sharding/Backup map directly to REPL/SHARD/BKUP objectives, and are core DBA knowledge |
| OFS400-02, 03 (Ops Manager users/clusters/monitoring) | **B** | The monitoring/security concepts themselves have value (mapping to SEC/PERF/DIAG), but they're delivered through **Ops Manager, a separate product**, and **there's no confidence** that Ops Manager itself falls within the MongoDB Associate DBA exam scope — flagged `NEEDS_CERTIFICATION_VERIFICATION` (see below) |
| OFS400-01 (Ops Manager intro/agent installation) | **B**, flagged `PRACTICAL_ONLY` | A pure Ops Manager product operational workflow, fairly distant from core mongod/mongosh DBA skills — judged practically relevant but not recommended as direct certification-question content |
| OFS400-04 (LDAP/OIDC, Backup, Ops Manager administration) | **B** (the Backup portion can be treated as supporting evidence for **A**) | The Backup/Restore concepts have value in supporting the BKUP objective; LDAP/OIDC/Diagnostic Archives are Ops Manager–specific administrative features, flagged `PRACTICAL_ONLY` |
| OA630 (Self-Hosted Security, all) | **A/B mixed** | Access Control/Encryption At Rest/Auditing/Secure Configuration map directly to the SEC objective (**A**); Network Hardening/Migrating to Automation are practical hardening tasks rather than core exam concepts (**B**) |
| OA620 (Ops Manager Sizing/Install/Config) | **B**, flagged `PRACTICAL_ONLY` | Entirely Ops Manager product-deployment details (Oplog Store/Blockstore/Filestore, HTTPS/TLS setup process) — practically valuable for "operating a MongoDB cluster," but not recommended as certification-bank content; this is product operations-manual material, not DBA conceptual knowledge |
| `MongoDB Training_webcomm教育訓練.pptx` | **A (high value)** | See the dedicated section below — content spans CRUD/Schema/Index/Replication/Sharding/Ops, and it's already been **curated for DBA purposes**, not a verbatim copy of the original vendor slides |
| `DBA考試範圍.jpg` | Not classified (metadata) | This is the organization's own annotation, not course content itself — used only as supporting reference, and will not be cited as a "course-material source" in any question |
| DEV400 (all 4 modules) | **D** | Both title and content are explicitly framed around "how developers can effectively use MongoDB in applications" (Array Query/Update techniques, Aggregation for applications, Schema Design Patterns for developer data modeling); `DBA考試範圍.jpg` also marks DEV400 as "supplementary" rather than core, consistent with this classification |
| DEV500 | **D** | Data Modeling & Schema Design — likewise developer-oriented modeling material |
| DA610 (Advanced Queries and Data Processing) | **D** | "Generating queries/pipelines from code" and "List Comprehension" are application-development skills, not DBA operational skills |
| DA640 (Application Optimization) | **D** | Explicitly a "Python application performance-tuning workshop," using a Test Harness to measure application throughput — application-development performance optimization, not database operations |
| DS110 (Atlas Search and Vector Search, all 4 modules) | **C** | Atlas Search/Vector Search are search/AI application specializations with no mapping to any of the existing 31 DBA objectives, and don't fall under "operations" either (closer to application development for a value-add feature) |
| `申請 MongoDB Atlas 雲端服務相關步驟.pdf` ("Steps for Signing Up for MongoDB Atlas Cloud Service") | Not classified (operational guide) | Purely the steps for signing up for an Atlas account and installing client tools — no conceptual content to classify |
| `題庫/必考.doc` ("Must-Know") | Unable to classify | See the "could not be parsed" list in the inventory document — content was never read |

## Mapping to the Existing 31 Objectives

**Existing objective IDs are used as-is wherever possible, with no new objectives added**
(per instructions: don't add new certification objectives just to accommodate course
material). The table below lists only the objectives the material genuinely supports; an
objective not listed here (e.g. `DBA-CRUD-003`, Aggregation) doesn't mean the material never
touches on it at all — rather, that content mainly falls under the Developer classification
(DA610 and DEV400-02 both cover Aggregation, but both are classified D), so there's no
category-A material directly supporting it.

| Objective | Domain / Topic | Supporting Category-A Material | Notes |
|---|---|---|---|
| DBA-ARCH-001/002/003 | Architecture & Fundamentals | MDB100-01, webcomm training material | |
| DBA-CRUD-001 | CRUD | MDB100-02, MDB100-03, webcomm training material | |
| DBA-CRUD-002 | Data Modeling | webcomm training material (normalization/denormalization) | DEV400-03/DEV500 also cover this but are classified D, not adopted |
| DBA-IDX-001/002/003 | Indexing | MDB200-01, MDB200-02, webcomm training material (the ESR rule, Compound Index) | |
| DBA-PERF-001 | Query & Index Performance | MDB200-02 (Indexing Design Fundamentals), webcomm training material | |
| DBA-PERF-002/003/004 | Monitoring / Profiling / Performance Diagnostics | MDB200-03, OFS400-03 (Ops Manager monitoring concepts provide supporting evidence, but the tool itself is category B) | |
| DBA-REPL-001/002/003/004 | Replication (full series) | MDB300-01, MDB300-02, webcomm training material (oplog, elections, read/write concern, priority/hidden members) | Material support for Replication is **very thorough**, including advanced detail like the RAFT election mechanism, Arbiter, and Durability |
| DBA-SHARD-001/002/003 | Sharding (full series) | MDB300-03, MDB300-04, webcomm training material (shard key, config server, jumbo chunk, data balancing) | Equally thorough support |
| DBA-SEC-001/002/003 | Authentication/Authorization/Encryption | MDB100-04, OA630 (Access Control, Encryption At Rest, Auditing, Secure Configuration) | OA630's Full version goes deeper on Encryption/Auditing than the current question bank |
| DBA-BKUP-001/002/003 | Logical/Physical Backup, PITR | MDB300-05 (mongodump/mongorestore, backup methods, filesystem backups), webcomm training material (Backup Stores) | This is currently the smallest domain in the question bank (12 questions), yet the material support is relatively thorough — see the expansion plan |
| DBA-ADMIN-001/002/003 | Deployment / Process & Config / Maintenance | OA630 (Secure Configuration, Migrating to Automation), OFS400 (Ops Manager Administration, excluding the parts flagged NEEDS_CERTIFICATION_VERIFICATION) | Some of this material is Ops Manager–specific; only the parts whose concepts transfer to core DBA operations are adopted |
| DBA-DIAG-001/002 | Diagnostic Commands / Troubleshooting | MDB200-03 (Database Profiler, Causes of Slow Operations), webcomm training material | |

### PRACTICAL_ONLY / NEEDS_CERTIFICATION_VERIFICATION List

The following material has practical value, but **there's no confidence** about whether it
falls within the official MongoDB Associate DBA exam scope, so it's flagged rather than
claimed as official exam content:

- **Operational details of the Ops Manager product itself** (all of OFS400, all of OA620,
  and OA630's Migrating to Automation) — `NEEDS_CERTIFICATION_VERIFICATION`. Ops Manager is a
  separate enterprise management product, and whether the MongoDB Associate DBA certification
  (which targets core mongod/mongosh operational skills) covers Ops Manager operational
  details needs to be checked against the official Study Guide (the official-source
  investigations in M9/M15 already confirmed that MongoDB does not publish full Domain
  weighting percentages, so the same conservative flagging approach continues here).
- **DEV400-04 Time Series** — `NEEDS_CERTIFICATION_VERIFICATION`. None of the current 31
  objectives mention Time Series at all, and it's unclear whether this is "a knowledge area
  outside the current objective set" or "genuinely out of exam scope" — needs a manual check
  against the official Study Guide to see whether this topic is already covered.
- **LDAP (explicitly marked deprecated in OFS400-04)** — `PRACTICAL_ONLY`. This is a feature
  the material itself marks as outdated; if included in the question bank, it must be clearly
  labeled as legacy behavior, not current best practice.

## Consistency Check Against Official Documentation

**No direct conflict was found between the course material and MongoDB's official
documentation / existing MongoDB knowledge** — this inventory relied mainly on "Topics we
cover" slides and spot-checked content, **not a line-by-line comparison of every piece of
material against official docs**, so "no conflict found" does not mean "guaranteed no
conflict" — it just means none turned up in the sampling. The following two points are worth
noting, but they are **not conflicts** — they're neutral, version-related observations:

- OFS400-04 explicitly marks LDAP as "deprecated," which is consistent with the direction of
  MongoDB's recent official documentation (moving toward OIDC) — not a conflict.
- The course slides carry version markers (e.g. `Release: 20251219`, `Release: 20251121`),
  showing this material is relatively recent (late 2025). Consistent with how the existing
  question bank annotates `source_type`, this time marker should be preserved if the material
  is ever folded into the question bank, since MongoDB's behavior evolves across versions.

If, when actually converting this material into questions later, any question's content turns
out to genuinely conflict with official documentation, it must be flagged
`COURSE_MATERIAL_CONFLICT` and surfaced for review first — no version of the conflicting
claims will be picked unilaterally (per instructions).

## Source Attribution Principles (Source Integrity, addressing Phase G)

**If this material is ever converted into questions, `source_type`/`source_refs` must never
be labeled as "MongoDB official exam question"** — this material is MongoDB's official
**training material** (instructor-led training materials), not actual exam questions, and not
a verifiable official exam-outline document like `certification_objectives.json`. Suggested
`source_type` categories (following the classification logic the question bank already uses,
see `docs/question-provenance-audit.md`):

| Scenario | Suggested `source_type` |
|---|---|
| Concept comes directly from official MongoDB training material (MDB100/200/300, OA630, and other category-A material) | `official_training_material` (a new category value that would need to be added to the question bank schema's list of valid values — not a new objective, just a new source_type label) |
| Concept comes from the internally compiled `webcomm教育訓練.pptx` | `internal_training_material` |
| Neither of the above, and it needs manual re-confirmation of official backing | Use the existing `NEEDS_VERIFICATION` |

(These two new `source_type` values have **not** been added to the schema or the codebase yet
— this is just a proposed naming convention for now; whether to actually add them depends on
review of the expansion plan and a decision on whether to proceed with question generation.)
