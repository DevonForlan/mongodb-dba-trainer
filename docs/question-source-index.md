# Question Source Index (M11)

A lookup table: `Objective` → `Question IDs` → `Sources`. This document is
generated programmatically from the `objective_id`/`source_refs` fields in
`questions/*.json` (see the generation method below) — **it is not
hand-maintained**. When M12 Validation later needs to look up "which official
documents does this objective's questions cite," it can query this document
directly, or read the `source_refs` field in `questions/*.json` itself directly
(this document is just a compiled view, for easier reading).

## Generation method

```text
for each objective in certification_objectives.json:
    questions = [q for q in questions/*.json if q.objective_id == objective.objective_id]
    sources = distinct(q.source_refs for q in questions)
```

## Index

### DBA-ARCH-001 — Understand MongoDB's document data model (BSON documents, collections, flexible schema)

Domain: Architecture & Fundamentals / Topic: Architecture Fundamentals / certification_relevance: `official_learning_path`

Questions (5): ARCH-002, ARCH-004, ARCH-005, ARCH-006, ARCH-007

Sources:
- https://www.mongodb.com/docs/manual/core/document/
- https://www.mongodb.com/docs/manual/core/databases-and-collections/

### DBA-ARCH-002 — Identify MongoDB storage engines and their role (WiredTiger as default)

Domain: Architecture & Fundamentals / Topic: Architecture Fundamentals / certification_relevance: `NEEDS_VERIFICATION`

Questions (5): ARCH-001, ARCH-008, ARCH-009, ARCH-010, ARCH-011

Sources:
- https://www.mongodb.com/docs/manual/faq/storage/
- https://www.mongodb.com/docs/manual/core/wiredtiger/

### DBA-ARCH-003 — Understand BSON data types

Domain: Architecture & Fundamentals / Topic: Architecture Fundamentals / certification_relevance: `supporting_documentation`

Questions (4): ARCH-003, ARCH-012, ARCH-013, ARCH-014

Sources:
- https://www.mongodb.com/docs/manual/reference/bson-types/

### DBA-CRUD-001 — Perform create, read, update, and delete operations at the shell/driver level

Domain: CRUD Operations & Data Modeling / Topic: CRUD / certification_relevance: `official_learning_path`

Questions (6): CRUD-001, CRUD-002, CRUD-003, CRUD-004, CRUD-005, CRUD-006

Sources:
- https://www.mongodb.com/docs/manual/reference/operator/query/
- https://www.mongodb.com/docs/manual/reference/method/db.collection.updateMany/
- https://www.mongodb.com/docs/manual/reference/method/db.collection.bulkWrite/

### DBA-CRUD-002 — Apply data modeling principles (embedding vs. referencing) appropriate to access patterns

Domain: CRUD Operations & Data Modeling / Topic: Data Modeling / certification_relevance: `official_learning_path`

Questions (6): CRUD-007, CRUD-008, CRUD-009, CRUD-010, CRUD-011, CRUD-012

Sources:
- https://www.mongodb.com/docs/manual/core/data-modeling-introduction/
- https://www.mongodb.com/docs/manual/tutorial/model-embedded-one-to-many-relationships-between-documents/
- https://www.mongodb.com/docs/manual/tutorial/model-referenced-one-to-many-relationships-between-documents/

### DBA-CRUD-003 — Use the aggregation framework to transform and analyze data

Domain: CRUD Operations & Data Modeling / Topic: Aggregation / certification_relevance: `official_learning_path`

Questions (6): CRUD-013, CRUD-014, CRUD-015, CRUD-016, CRUD-017, CRUD-018

Sources:
- https://www.mongodb.com/docs/manual/core/aggregation-pipeline/
- https://www.mongodb.com/docs/manual/core/aggregation-pipeline-limits/
- https://www.mongodb.com/docs/manual/reference/operator/aggregation/group/
- https://www.mongodb.com/docs/manual/core/aggregation-pipeline-optimization/

### DBA-IDX-001 — Identify the appropriate index type for a given query pattern

Domain: Indexing & Query Performance / Topic: Indexing / certification_relevance: `official_learning_path`

Questions (5): IDX-001, IDX-004, IDX-005, IDX-006, IDX-007

Sources:
- https://www.mongodb.com/docs/manual/core/index-multikey/
- https://www.mongodb.com/docs/manual/core/index-hashed/
- https://www.mongodb.com/docs/manual/core/index-text/

### DBA-IDX-002 — Use explain() to analyze a query's execution plan

Domain: Indexing & Query Performance / Topic: Indexing / certification_relevance: `supporting_documentation`

Questions (5): IDX-002, IDX-008, IDX-009, IDX-010, PERF-002

Sources:
- https://www.mongodb.com/docs/manual/tutorial/analyze-query-plan/
- https://www.mongodb.com/docs/manual/reference/explain-results/
- https://www.mongodb.com/docs/manual/core/query-optimization/

### DBA-IDX-003 — Understand compound index field order and prefix rules

Domain: Indexing & Query Performance / Topic: Indexing / certification_relevance: `NEEDS_VERIFICATION`

Questions (5): IDX-003, IDX-011, IDX-012, IDX-013, IDX-014

Sources:
- https://www.mongodb.com/docs/manual/core/index-compound/
- https://www.mongodb.com/docs/manual/tutorial/sort-results-with-indexes/
- https://www.mongodb.com/docs/manual/core/query-optimization/

### DBA-PERF-001 — Evaluate index and query performance (Study Guide objective referenced as "3.1" in official forum)

Domain: Indexing & Query Performance / Topic: Query & Index Performance / certification_relevance: `exam_objective`

Questions (10): IDX-015, IDX-016, IDX-017, IDX-018, IDX-019, IDX-020, IDX-021, IDX-022, IDX-023, IDX-024

Sources:
- https://www.mongodb.com/docs/manual/reference/explain-results/
- https://www.mongodb.com/docs/manual/tutorial/sort-results-with-indexes/
- https://www.mongodb.com/docs/manual/core/query-optimization/
- https://www.mongodb.com/docs/manual/tutorial/create-queries-that-ensure-selectivity/
- https://www.mongodb.com/docs/manual/reference/method/cursor.sort/
- https://www.mongodb.com/docs/manual/reference/method/cursor.hint/
- https://www.mongodb.com/docs/manual/applications/indexes/
- https://www.mongodb.com/docs/manual/core/index-compound/

### DBA-PERF-002 — Use monitoring tools to observe database operations and resource usage

Domain: Monitoring & Diagnostics / Topic: Monitoring / certification_relevance: `NEEDS_VERIFICATION`

Questions (6): DIAG-001, DIAG-002, DIAG-003, DIAG-004, DIAG-005, PERF-001

Sources:
- https://www.mongodb.com/docs/manual/reference/program/mongotop/
- https://www.mongodb.com/docs/manual/reference/program/mongostat/
- https://www.mongodb.com/docs/manual/reference/command/serverStatus/
- https://www.mongodb.com/docs/manual/reference/command/collStats/
- https://www.mongodb.com/docs/manual/reference/command/dbStats/

### DBA-PERF-003 — Use the database profiler to identify slow operations

Domain: Monitoring & Diagnostics / Topic: Profiling / certification_relevance: `official_learning_path`

Questions (5): DIAG-006, DIAG-007, DIAG-008, DIAG-009, DIAG-010

Sources:
- https://www.mongodb.com/docs/manual/tutorial/manage-the-database-profiler/
- https://www.mongodb.com/docs/manual/reference/database-profiler/

### DBA-PERF-004 — Diagnose common causes of poor performance

Domain: Monitoring & Diagnostics / Topic: Performance Diagnostics / certification_relevance: `NEEDS_VERIFICATION`

Questions (6): DIAG-011, DIAG-012, DIAG-013, DIAG-014, DIAG-015, PERF-003

Sources:
- https://www.mongodb.com/docs/manual/administration/performance-tuning/
- https://www.mongodb.com/docs/manual/faq/diagnostics/
- https://www.mongodb.com/docs/manual/data-modeling/design-antipatterns/bloated-documents/
- https://www.mongodb.com/docs/manual/reference/database-profiler/

### DBA-REPL-001 — Understand replica set member roles and behavior

Domain: Replication / Topic: Replica Set Architecture / certification_relevance: `official_learning_path`

Questions (5): REPL-004, REPL-005, REPL-006, REPL-007, REPL-008

Sources:
- https://www.mongodb.com/docs/manual/core/replica-set-members/

### DBA-REPL-002 — Understand replica set elections and failover behavior

Domain: Replication / Topic: Elections & Failover / certification_relevance: `official_learning_path`

Questions (6): REPL-001, REPL-003, REPL-009, REPL-010, REPL-011, REPL-012

Sources:
- https://www.mongodb.com/docs/manual/core/replica-set-elections/
- https://www.mongodb.com/docs/manual/reference/method/rs.stepDown/

### DBA-REPL-003 — Understand read preference modes and their trade-offs

Domain: Replication / Topic: Read/Write Semantics / certification_relevance: `supporting_documentation`

Questions (5): REPL-002, REPL-013, REPL-014, REPL-015, REPL-016

Sources:
- https://www.mongodb.com/docs/manual/core/read-preference/
- https://www.mongodb.com/docs/manual/reference/read-preference/

### DBA-REPL-004 — Understand write concern and its impact on durability and consistency

Domain: Replication / Topic: Read/Write Semantics / certification_relevance: `supporting_documentation`

Questions (5): REPL-017, REPL-018, REPL-019, REPL-020, REPL-021

Sources:
- https://www.mongodb.com/docs/manual/core/journaling/
- https://www.mongodb.com/docs/manual/reference/write-concern/
- https://www.mongodb.com/docs/manual/core/replica-set-write-concern/

### DBA-SHARD-001 — Identify the function of sharding (Study Guide objective quoted as "1.4")

Domain: Sharding / Topic: Sharding Fundamentals / certification_relevance: `exam_objective`

Questions (10): SHARD-001, SHARD-002, SHARD-003, SHARD-004, SHARD-005, SHARD-006, SHARD-007, SHARD-008, SHARD-009, SHARD-010

Sources:
- https://www.mongodb.com/docs/manual/core/sharding-introduction/
- https://www.mongodb.com/docs/manual/core/sharded-cluster-components/

### DBA-SHARD-002 — Understand shard key selection and its impact on data distribution

Domain: Sharding / Topic: Shard Key Selection / certification_relevance: `NEEDS_VERIFICATION`

Questions (5): SHARD-011, SHARD-012, SHARD-013, SHARD-014, SHARD-015

Sources:
- https://www.mongodb.com/docs/manual/core/sharding-choose-a-shard-key/
- https://www.mongodb.com/docs/manual/core/sharding-shard-key/

### DBA-SHARD-003 — Identify the components of a sharded cluster

Domain: Sharding / Topic: Sharded Cluster Components / certification_relevance: `NEEDS_VERIFICATION`

Questions (5): SHARD-016, SHARD-017, SHARD-018, SHARD-019, SHARD-020

Sources:
- https://www.mongodb.com/docs/manual/core/sharded-cluster-query-router/
- https://www.mongodb.com/docs/manual/core/sharded-cluster-components/
- https://www.mongodb.com/docs/manual/core/sharded-cluster-config-servers/
- https://www.mongodb.com/docs/manual/core/sharded-cluster-shards/

### DBA-SEC-001 — Configure authentication mechanisms

Domain: Security / Topic: Authentication / certification_relevance: `official_learning_path`

Questions (5): SEC-003, SEC-005, SEC-006, SEC-007, SEC-008

Sources:
- https://www.mongodb.com/docs/manual/core/security-scram/
- https://www.mongodb.com/docs/manual/core/authentication/
- https://www.mongodb.com/docs/manual/core/security-x.509/

### DBA-SEC-002 — Implement role-based access control (RBAC)

Domain: Security / Topic: Authorization / certification_relevance: `official_learning_path`

Questions (6): SEC-001, SEC-002, SEC-009, SEC-010, SEC-011, SEC-012

Sources:
- https://www.mongodb.com/docs/manual/core/authorization/
- https://www.mongodb.com/docs/manual/reference/built-in-roles/
- https://www.mongodb.com/docs/manual/core/security-users/

### DBA-SEC-003 — Configure encryption in transit and at rest

Domain: Security / Topic: Encryption / certification_relevance: `supporting_documentation`

Questions (5): SEC-004, SEC-013, SEC-014, SEC-015, SEC-016

Sources:
- https://www.mongodb.com/docs/manual/core/security-transport-encryption/
- https://www.mongodb.com/docs/manual/core/security-encryption-at-rest/

### DBA-BKUP-001 — Perform logical backups and restores

Domain: Backup & Restore / Topic: Logical Backup / certification_relevance: `supporting_documentation`

Questions (4): BKUP-001, BKUP-004, BKUP-005, BKUP-006

Sources:
- https://www.mongodb.com/docs/database-tools/mongodump/
- https://www.mongodb.com/docs/database-tools/mongorestore/

### DBA-BKUP-002 — Understand filesystem snapshot backup strategies

Domain: Backup & Restore / Topic: Physical Backup / certification_relevance: `supporting_documentation`

Questions (4): BKUP-002, BKUP-007, BKUP-008, BKUP-009

Sources:
- https://www.mongodb.com/docs/manual/core/backups/
- https://www.mongodb.com/docs/manual/tutorial/restore-replica-set-from-backup/

### DBA-BKUP-003 — Implement point-in-time recovery using a consistent snapshot plus the oplog

Domain: Backup & Restore / Topic: Point-in-Time Recovery / certification_relevance: `supporting_documentation`

Questions (4): BKUP-003, BKUP-010, BKUP-011, BKUP-012

Sources:
- https://www.mongodb.com/docs/manual/core/replica-set-oplog/
- https://www.mongodb.com/docs/manual/core/backups/
- https://www.mongodb.com/docs/database-tools/mongorestore/

### DBA-ADMIN-001 — Deploy and configure a MongoDB instance or replica set

Domain: Server & Cluster Administration / Topic: Deployment / certification_relevance: `official_learning_path`

Questions (5): ADMIN-001, ADMIN-002, ADMIN-003, ADMIN-004, ADMIN-005

Sources:
- https://www.mongodb.com/docs/manual/reference/configuration-options/
- https://www.mongodb.com/docs/manual/tutorial/deploy-replica-set/
- https://www.mongodb.com/docs/manual/administration/production-notes/

### DBA-ADMIN-002 — Manage MongoDB processes and configuration files

Domain: Server & Cluster Administration / Topic: Process & Configuration Management / certification_relevance: `NEEDS_VERIFICATION`

Questions (4): ADMIN-006, ADMIN-007, ADMIN-008, ADMIN-009

Sources:
- https://www.mongodb.com/docs/manual/reference/configuration-options/
- https://www.mongodb.com/docs/manual/reference/program/mongod/

### DBA-ADMIN-003 — Perform version upgrades and routine cluster maintenance

Domain: Server & Cluster Administration / Topic: Maintenance / certification_relevance: `NEEDS_VERIFICATION`

Questions (4): ADMIN-010, ADMIN-011, ADMIN-012, ADMIN-013

Sources:
- https://www.mongodb.com/docs/manual/tutorial/upgrade-revision/
- https://www.mongodb.com/docs/manual/reference/command/setFeatureCompatibilityVersion/

### DBA-DIAG-001 — Use diagnostic commands to inspect server and operation state

Domain: Diagnostics & Debugging / Topic: Diagnostic Commands / certification_relevance: `official_learning_path`

Questions (5): DIAG-016, DIAG-017, DIAG-018, DIAG-019, DIAG-020

Sources:
- https://www.mongodb.com/docs/manual/reference/method/db.currentOp/
- https://www.mongodb.com/docs/manual/reference/method/db.killOp/
- https://www.mongodb.com/docs/manual/reference/log-messages/

### DBA-DIAG-002 — Debug common operational issues (connectivity, replication lag, resource exhaustion)

Domain: Diagnostics & Debugging / Topic: Troubleshooting / certification_relevance: `NEEDS_VERIFICATION`

Questions (4): DIAG-021, DIAG-022, DIAG-023, DIAG-024

Sources:
- https://www.mongodb.com/docs/manual/tutorial/troubleshoot-replica-sets/
- https://www.mongodb.com/docs/manual/reference/command/serverStatus/
- https://www.mongodb.com/docs/manual/faq/diagnostics/

## Summary Statistics

```text
Total objectives: 31
Total questions (sum across objectives, questions with multiple mappings counted once per mapping): 165
```
