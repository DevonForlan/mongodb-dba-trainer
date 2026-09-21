# Certification Objective Map (M9)

This document is the formal `Domain → Topic → Objective → Subtopic` mapping for the `MongoDB Associate Database Administrator` certification. The machine-readable version lives in [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json), and the two must stay consistent with each other (enforced by pytest).

**Read [`certification-sources.md`](certification-sources.md) before reading this document.** This mapping is not a verbatim transcription of the official Study Guide — during the investigation, `learn.mongodb.com` (where the actual official Study Guide content lives) turned out to be a JavaScript-rendered site that the tools available for this investigation could not read the real content of, only the page title. This mapping is a best-effort reconstruction based on cross-referencing the handful of official pages whose content could actually be read, citations from staff/candidates on the official forums, and unofficial sources.

## Three-Tier Source Confidence (every objective must be tagged with one)

This is the core rule from M9 and must not be conflated:

| `certification_relevance` | Meaning | Example |
|---|---|---|
| `exam_objective` | Direct evidence (verbatim official page text, or a candidate/staff member explicitly citing the Study Guide's numbering and wording on the official forums) confirms this is a formally examined objective | Sharding's "1.4 Identify the function of sharding" |
| `official_learning_path` | Taught by an official page or an officially recommended MongoDB University course (M001/M103/M201/M310/M312), but with no direct evidence that it is definitely tested | CRUD, Aggregation, RBAC |
| `supporting_documentation` | Knowledge that standard MongoDB documentation covers and that a DBA must understand in practice, but that is neither a confirmed official exam objective nor mapped to a specific Learning Path course | Details of how explain() works, how the oplog actually operates |
| `NEEDS_VERIFICATION` | No sufficient evidence was found to support any of the first three tiers — this is a reasonable guess that "this topic is likely important" | Most fine-grained subtopics |

**Rule (repeated because it matters)**: MongoDB University teaching a topic does not mean "this will definitely be on the exam." Upgrading `official_learning_path` directly to `exam_objective` is prohibited.

---

## Domain Overview

Following this investigation, it is recommended to expand the project's current **6 domains to 10**. The first 6 already exist in `curriculum/topics.json`; the latter 4 are gaps discovered during this investigation that currently have no corresponding questions/topics at all.

| # | Domain | Current Project Status | # Objectives | Highest Confidence Level |
|---|---|---|---|---|
| 1 | Architecture & Fundamentals | Exists (`ARCH-1`) | 3 | official_learning_path |
| 2 | CRUD Operations & Data Modeling | **Missing** | 3 | official_learning_path |
| 3 | Indexing & Query Performance | Exists (`IDX-1`, though officially Indexing and Performance are treated as one combined subject) | 3 | official_learning_path |
| 4 | Monitoring & Diagnostics | Currently folded into `PERF-1`; may officially be a separate subject | 3 | official_learning_path |
| 5 | Replication | Exists (`REPL-1`) | 4 | official_learning_path |
| 6 | Sharding | **Missing, and currently the highest-confidence gap** | 3 | **exam_objective** (the only directly confirmed one) |
| 7 | Security | Exists (`SEC-1`) | 3 | official_learning_path |
| 8 | Backup & Restore | Exists (`BKUP-1`) | 3 | supporting_documentation |
| 9 | Server & Cluster Administration | **Missing** | 3 | official_learning_path |
| 10 | Diagnostics & Debugging | **Missing** (overlaps with #4, see note below) | 2 | official_learning_path |

**Total: 10 domains, roughly 16 topics, 31 objectives.**

> Why "roughly" 16 topics: the `topic` field under each objective isn't always unique (e.g. Backup & Restore has 3 distinct topics underneath it), so the actual topic count should be taken from the distinct `(domain, topic)` combinations that appear in `curriculum/certification_objectives.json`.

### Note on the Overlap Between Domain #4 and #10

"Monitoring & Diagnostics" (mentioned as "monitoring" on the official professional-certification page) and "Diagnostics & Debugging" (the M312 course name mentioned in a 2019 forum post) **may in fact be the same content referred to by two different names from two different sources**, or they may be two genuinely distinct areas. This investigation could not determine which, so it deliberately keeps them as two candidate domains, both tagged `NEEDS_VERIFICATION` for the possibility of merging, rather than guessing an answer and merging them on our own. This is also documented in [`curriculum-migration-plan.md`](curriculum-migration-plan.md).

---

## Full Domain → Topic → Objective Tree

```text
Certification: MongoDB Associate Database Administrator
│
├── Domain: Architecture & Fundamentals                          [existing: ARCH-1]
│   └── Topic: Architecture Fundamentals
│       ├── DBA-ARCH-001  Document data model (BSON/collection/flexible schema)      [official_learning_path]
│       ├── DBA-ARCH-002  Storage engines (WiredTiger)                              [NEEDS_VERIFICATION]
│       └── DBA-ARCH-003  BSON data types                                            [supporting_documentation]
│
├── Domain: CRUD Operations & Data Modeling                       [MISSING from curriculum]
│   ├── Topic: CRUD
│   │   └── DBA-CRUD-001  CRUD operations at shell/driver level                       [official_learning_path]
│   ├── Topic: Data Modeling
│   │   └── DBA-CRUD-002  Embedding vs referencing                                    [official_learning_path]
│   └── Topic: Aggregation
│       └── DBA-CRUD-003  Aggregation framework                                       [official_learning_path]
│
├── Domain: Indexing & Query Performance                          [existing: IDX-1]
│   ├── Topic: Indexing
│   │   ├── DBA-IDX-001  Index type selection                                         [official_learning_path]
│   │   ├── DBA-IDX-002  Analyzing execution plans with explain()                     [supporting_documentation]
│   │   └── DBA-IDX-003  Compound index field order / prefix rules                    [NEEDS_VERIFICATION]
│   └── Topic: Query & Index Performance
│       └── DBA-PERF-001  Index/query performance (official citation "3.1")           [**exam_objective**]
│
├── Domain: Monitoring & Diagnostics                              [currently folded into PERF-1]
│   ├── Topic: Monitoring
│   │   └── DBA-PERF-002  Monitoring tools (mongostat/mongotop/serverStatus)          [NEEDS_VERIFICATION]
│   ├── Topic: Profiling
│   │   └── DBA-PERF-003  Database profiler                                           [official_learning_path]
│   └── Topic: Performance Diagnostics
│       └── DBA-PERF-004  Diagnosing common performance problems                      [NEEDS_VERIFICATION]
│
├── Domain: Replication                                           [existing: REPL-1]
│   ├── Topic: Replica Set Architecture
│   │   └── DBA-REPL-001  Member roles (Primary/Secondary/Arbiter)                    [official_learning_path]
│   ├── Topic: Elections & Failover
│   │   └── DBA-REPL-002  Elections and failover                                      [official_learning_path]
│   └── Topic: Read/Write Semantics
│       ├── DBA-REPL-003  Read preference                                            [supporting_documentation]
│       └── DBA-REPL-004  Write concern                                              [supporting_documentation]
│
├── Domain: Sharding                                              [MISSING from curriculum — highest-confidence gap]
│   ├── Topic: Sharding Fundamentals
│   │   └── DBA-SHARD-001  The purpose of sharding (official citation "1.4")           [**exam_objective**]
│   ├── Topic: Shard Key Selection
│   │   └── DBA-SHARD-002  Shard key selection                                        [NEEDS_VERIFICATION]
│   └── Topic: Sharded Cluster Components
│       └── DBA-SHARD-003  mongos / config server / shard                            [NEEDS_VERIFICATION]
│
├── Domain: Security                                              [existing: SEC-1]
│   ├── Topic: Authentication
│   │   └── DBA-SEC-001  Authentication mechanisms (SCRAM/x.509/LDAP)                  [official_learning_path]
│   ├── Topic: Authorization
│   │   └── DBA-SEC-002  RBAC                                                         [official_learning_path]
│   └── Topic: Encryption
│       └── DBA-SEC-003  Encryption in transit / at rest                              [supporting_documentation]
│
├── Domain: Backup & Restore                                      [existing: BKUP-1]
│   ├── Topic: Logical Backup
│   │   └── DBA-BKUP-001  mongodump/mongorestore                                      [supporting_documentation]
│   ├── Topic: Physical Backup
│   │   └── DBA-BKUP-002  Filesystem snapshots                                        [supporting_documentation]
│   └── Topic: Point-in-Time Recovery
│       └── DBA-BKUP-003  Snapshot + oplog                                            [supporting_documentation]
│
├── Domain: Server & Cluster Administration                       [MISSING from curriculum]
│   ├── Topic: Deployment
│   │   └── DBA-ADMIN-001  Deploying and configuring a MongoDB instance/replica set     [official_learning_path]
│   ├── Topic: Process & Configuration Management
│   │   └── DBA-ADMIN-002  Process and configuration file management                   [NEEDS_VERIFICATION]
│   └── Topic: Maintenance
│       └── DBA-ADMIN-003  Version upgrades and maintenance                            [NEEDS_VERIFICATION]
│
└── Domain: Diagnostics & Debugging                               [MISSING from curriculum, possibly overlaps with Monitoring]
    ├── Topic: Diagnostic Commands
    │   └── DBA-DIAG-001  Diagnostic commands (currentOp/serverStatus/log)              [official_learning_path]
    └── Topic: Troubleshooting
        └── DBA-DIAG-002  Troubleshooting common operational issues                    [NEEDS_VERIFICATION]
```

---

## Official Objective → Current Project Domain/Topic Mapping

Following the format requested by the user (`Official Objective → Current Project Domain → Current Topic`), listing only what the **project currently has questions for**, or what has been **confirmed as a new gap**:

```text
DBA-ARCH-*        → Architecture (Domain)     → Architecture Fundamentals (Topic)     [has questions]
DBA-CRUD-*        → (no corresponding Domain yet)                                     [new gap, see migration plan]
DBA-IDX-001~003   → Indexing (Domain)         → Indexing (Topic)                      [has questions]
DBA-PERF-001      → Indexing (Domain, tentative) → Performance (Topic, tentative)     [has questions, but the official numbering suggests this may actually belong under Indexing]
DBA-PERF-002~004  → Performance (Domain)      → Performance (Topic)                   [has questions, but the official placement of monitoring/diagnostic details is unclear]
DBA-REPL-*        → Replication (Domain)      → Replication (Topic)                   [has questions]
DBA-SHARD-*       → (no corresponding Domain yet)                                     [new gap, and the highest-confidence exam_objective gap]
DBA-SEC-*         → Security (Domain)         → Security (Topic)                      [has questions]
DBA-BKUP-*        → Backup (Domain)           → Backup & Restore (Topic)              [has questions]
DBA-ADMIN-*       → (no corresponding Domain yet)                                     [new gap]
DBA-DIAG-*        → (no corresponding Domain yet, or folded into Performance)          [new gap]
```

Uncertain/conflicting points (e.g. whether `DBA-PERF-001` really belongs under Indexing or should stand as its own domain) are not forced into a single answer — they remain marked "tentative." See [`curriculum-migration-plan.md`](curriculum-migration-plan.md) for the actual restructuring recommendation.
