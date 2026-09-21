# Question Bank Gap Analysis & Expansion Plan (V1.1 Phase E/F)

**This document is only a candidate plan — no questions were actually added in this
pass.** All figures are derived by working backward from the course-material
analysis in [`course-material-dba-mapping.md`](course-material-dba-mapping.md);
they are not padded numbers pulled from a template.

## 1. Current State Overview (165 questions)

| Dimension | Result |
|---|---|
| Question type distribution | single 134 (81%) / multiple 31 (19%) |
| Difficulty distribution | easy 42 / medium 90 / hard 33 |
| `source_type` | official_documentation 145 / self-authored 20 |
| `verification_status` | VERIFIED_DOCUMENTATION 145 / PROTOTYPE_ONLY 20 |
| Objective coverage | 31/31 (100%, confirmed in M9) |
| UNMAPPED questions | 0 |

There's no meaningful skew in question type or difficulty distribution (the
single/multiple ratio and easy/medium/hard ratio are both reasonable), so there's
no need to generate questions purely to "fix a distribution."

## 2. One thing to clear up first: "Performance has only 3 questions" is a misleading legacy artifact, not a real gap

`topics.json` has a topic flagged `"legacy": true`, `PERF-1` (shown with domain
`Performance (legacy)`), which genuinely only has 3 questions under it. **But this
is leftover topic classification from before the M10 Curriculum Expansion** — the
objectives that map to `PERF-1` (`DBA-PERF-002`/`DBA-IDX-002`/`DBA-PERF-004`)
**now each have their own, more granular new topics** (`diag-monitoring`,
`indexing-query-performance`, `diag-performance-diagnostics`), and those new
topics actually have a solid number of questions:

| Objective | New Topic | Question count |
|---|---|---|
| DBA-PERF-001 (exam_objective, highest relevance) | indexing-query-performance | **10** |
| DBA-PERF-002 | diag-monitoring | 6 |
| DBA-PERF-003 | diag-profiling | 5 |
| DBA-PERF-004 | diag-performance-diagnostics | 6 |
| DBA-IDX-001/002/003 | IDX-1 + indexing-query-performance | 5/5/5 |

The current "Indexing & Query Performance" + "Monitoring & Diagnostics" domains
together total **48 questions** — they're the two best-covered domains in the
question bank, not the weakest. **Conclusion: expanding the bank just because you
saw "Performance: 3" would be a mistake** — that number is a false signal caused
by leftover classification, not a real gap. The objectives that actually cover
Performance/Indexing already have plenty of supporting evidence. The course
material (the full MDB200 series, and the ESR principles in the webcomm training
material) does support this area, but there's no urgency to expand it.

(If this is ever addressed, the appropriate fix would be to eventually
re-categorize the 3 questions under the legacy `PERF-1` topic into their
corresponding new topics — that's a data cleanup task, not question addition. It's
out of scope for this analysis; it's just noted here for the record.)

## 3. The real gap: question counts at the domain level

| Domain | Current count | Relative rank |
|---|---|---|
| Indexing & Query Performance | 24 | Most |
| Monitoring & Diagnostics | 24 | Most |
| Replication | 21 | |
| Sharding | 20 | |
| CRUD Operations & Data Modeling | 18 | |
| Security | 16 | |
| Architecture & Fundamentals | 14 | |
| Server & Cluster Administration | 13 | Second fewest |
| **Backup & Restore** | **12** | **Fewest** |
| ~~Performance (legacy)~~ | ~~3~~ | Legacy classification artifact, see above; excluded from ranking |

**Backup & Restore (12 questions) and Server & Cluster Administration (13
questions) are the two domains with genuinely the fewest questions**, and the
course material provides real, concrete support for both areas (this isn't a case
of "the material is thin so we had to under-cover it").

## 4. Expansion recommendations (listed by objective; only items with a proposed change are listed)

| Domain | Topic | Objective | Current count | Related material | Proposed addition | Priority | Rationale |
|---|---|---|---|---|---|---|---|
| Backup & Restore | Logical Backup | DBA-BKUP-001 | 4 | MDB300-05 (mongodump/mongorestore, backup methods), webcomm training material | **+3** | **High** | One of the domains with the fewest questions; the material covers `mongodump`/`mongorestore` operational details and considerations thoroughly, and objective support is explicit (`supporting_documentation`) |
| Backup & Restore | Physical Backup | DBA-BKUP-002 | 4 | MDB300-05 (filesystem backups), OFS400-04 (Ops Manager backups — note Ops Manager-specific parts should not be used directly) | **+3** | **High** | Same as above; the material includes an actual filesystem backup workflow to draw on |
| Backup & Restore | Point-in-Time Recovery | DBA-BKUP-003 | 4 | MDB300-05 (backup planning concepts), oplog-related content (webcomm training material) | **+2** | Medium | Material support for PITR is somewhat weaker than the previous two items (no material specifically covers PITR mechanics in depth — only conceptual backup-planning content), so the proposed addition count is lower |
| Server & Cluster Administration | Deployment | DBA-ADMIN-001 | 5 | OA630 (Secure Configuration), OA620 (Installation & Configuration, excluding Ops Manager-specific parts) | **+2** | Medium | The material is mostly focused on the Ops Manager deployment workflow; once Ops Manager-specific operations are excluded, there's less material that translates into core DBA deployment concepts |
| Server & Cluster Administration | Process & Configuration Management | DBA-ADMIN-002 | 4 | OA630 (Secure Configuration chapter) | **+3** | Medium | The Secure Configuration content is closely related to core (non-Ops-Manager-specific) operational configuration, and material support here is relatively solid |
| Server & Cluster Administration | Maintenance | DBA-ADMIN-003 | 4 | OFS400-04 (Ops Manager Administration: Alerts/Audits/Diagnostic Archives, Ops Manager-specific) | **+1** | Low | Nearly all of the material is Ops Manager-specific operations (`NEEDS_CERTIFICATION_VERIFICATION`), so there's limited material that translates into core operational questions — recommend a small addition or holding off |
| Architecture & Fundamentals | Architecture Fundamentals | DBA-ARCH-003 | 4 | MDB100-01, webcomm training material | **+2** | Low | `certification_relevance` is already `supporting_documentation` (not core exam content); the existing 4 questions are already a normal count among the three ARCH objectives — this is just a modest top-up |
| Security | Encryption | DBA-SEC-003 | 5 | **OA630 (dedicated, thorough Encryption At Rest chapter)** | **+3** | Medium | The material's depth on encryption actually exceeds what the current question count reflects — worth reinforcing |
| Sharding | Shard Key Selection | DBA-SHARD-002 | 5 | MDB300-03, MDB300-04 (Shard Key Range/Cardinality, moveRange) | **+2** | Low | Sharding overall is already a well-covered domain (20 questions); this is just a minor top-up on shard key selection detail |
| Sharding | Sharded Cluster Components | DBA-SHARD-003 | 5 | MDB300-03 (Config Servers and other components), webcomm training material | **+2** | Low | Same as above |

**Total proposed additions: 25 questions** (165 → **190**).

**Domains explicitly not recommended for expansion**: Indexing & Query
Performance, Monitoring & Diagnostics (already the two best-covered domains, see
Section 2); CRUD Operations & Data Modeling (18 questions — material support for
Class A content here is limited: DEV400/DA610 cover Aggregation/Schema in more
depth, but both were rated Class D and excluded; MDB100's own depth on CRUD is
exactly what the current question bank already reflects, with no obvious extra
material available); Replication (21 questions — material support is thorough,
but the count is already the third-highest, so there's no pressing gap).

## 5. High-value single source: `MongoDB Training_webcomm教育訓練.pptx`

This internal company training material spans eight objective groups —
ARCH/CRUD/IDX/PERF/REPL/SHARD/ADMIN/BKUP — and is content that has **already been
organized for DBA purposes** (not verbatim vendor slides). If new questions are
ever actually generated, this material is the highest-value single starting
point — particularly for the depth of its coverage of Replication (oplog,
elections, read/write concern, priority/hidden members) and Sharding (shard key,
config servers, jumbo chunks), both of which line up well in terminology and
angle with the existing question bank.

## 6. Suggested execution approach (for reference; not being done in this pass)

If you decide to proceed with this later, the suggested order is:

1. Start with Backup & Restore (+8, highest priority — the material is
   concentrated in a single MDB300-05 module, so the source is easy to track)
2. Then Security - Encryption (+3, the Encryption At Rest chapter in OA630)
3. Then the **non-Ops-Manager-specific** parts of Server & Cluster
   Administration (+6)
4. Finally, the small top-ups to Architecture/Sharding (+8)
5. For each new batch of questions, tag `source_type` per the Source Integrity
   section of [`course-material-dba-mapping.md`](course-material-dba-mapping.md)
   (`official_training_material` / `internal_training_material` — need to decide
   first whether to add these two new `source_type` values) — it must never be
   tagged as `official_exam_question`
6. If `NEEDS_CERTIFICATION_VERIFICATION` content (Ops Manager-specific
   operations, Time Series) is ever incorporated, `certification_relevance` must
   be honestly tagged as `NEEDS_VERIFICATION` — it cannot be upgraded to
   `exam_objective` just because the material happens to be detailed

## 7. Consistency with the question bank's existing principles

Following the provenance-auditing habit already established in M9/M11
(`docs/question-provenance-audit.md`): every new question must record
`source_type`/`source_refs`/`verification_status`. The course material itself is
not "official exam questions" — it's either "official training material" or
"internally organized material," and that distinction needs to be clearly tagged
in the data from the start, rather than discovering later, at audit time, that it
can no longer be told apart.
