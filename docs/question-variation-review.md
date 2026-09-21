# Question Variation Review (M12 Manual Quality Check)

A question-by-question review of the **32 base questions** in the M12 pilot
(`questions/variants/pilot.json`), confirming that the wording variants, answer
variants, and distractor pools show no semantic drift, no change to the correct
answer, no ambiguous options, and no mismatch with the source material. Method:
run `app/services/question_variation.build_presentation()` against each question
to generate two distinct presentations from different seeds (simulating what two
different sessions would see), then compare wording, options, and correct answer
between the base and the variant.

**Coverage: 32 questions (above the required minimum of 20), with all 10 domains
represented by at least one question.** The per-question results follow.

## Review criteria

| Item | Description |
|---|---|
| Semantic drift | Whether the variant wording still asks about the same thing, the same objective |
| Answer change | Whether the "text" of the correct answer computed from the two seeds still represents the same concept |
| Ambiguity | Whether any option added to the `distractor_pool` creates a "both could be correct" concern with the correct answer or with another option |
| Source mismatch | Whether the variant introduces a new fact not supported by the base question's `source_refs` |

## Per-question results

| Base Question | Domain | Objective | Changed wording | Changed distractors | Source | Review result |
|---|---|---|---|---|---|---|
| ARCH-004 | Architecture | DBA-ARCH-001 | 2 rewrites ("which field does MongoDB auto-generate..." / "During an insert operation where..."), both asking about the same `_id`/ObjectId auto-generation mechanism | +2 (UUID/RFC4122, the CouchDB `_rev` concept), both clearly incorrect and explained as such | `/docs/manual/core/document/` | PASS |
| ARCH-008 | Architecture | DBA-ARCH-002 | 2 rewrites, both asking about the default storage engine | +2 (LevelDB, "BSON Engine"), both nonexistent/incorrect engines | `/docs/manual/core/wiredtiger/` | PASS |
| ARCH-012 | Architecture | DBA-ARCH-003 | 2 rewrites, both asking about the 12-byte composition of an ObjectId | +2 (a hash/checksum claim, an incorrect 8+4 byte composition), both with a concrete rebuttal | `/docs/manual/reference/bson-types/` | PASS |
| CRUD-001 | CRUD | DBA-CRUD-001 | 2 rewrites, both asking about using `$elemMatch` to match "the same array element"; correct_answer has only 1 entry, and answer_variants correctly omits it | +2 (a fixed-index-0 approach, a split-condition approach), both common but incorrect query patterns | `/docs/manual/reference/operator/query/` | PASS |
| CRUD-007 | CRUD | DBA-CRUD-002 | 2 rewrites, both asking about the core principle behind embedding vs. referencing (access patterns) | +2 (minimizing disk space, document count), neither is an official principle | `/docs/manual/core/data-modeling-introduction/` | PASS |
| CRUD-013 | CRUD | DBA-CRUD-003 | 2 rewrites, both asking about the role of `$match` | +2 (processes only the first document, a sorting function), both common misconceptions about `$match` | `/docs/manual/core/aggregation-pipeline/` | PASS |
| REPL-005 | Replication | DBA-REPL-001 | 2 rewrites, both asking about the maximum number of voting members | +2 (25, 5), neither matches the official documented limit (7) | `/docs/manual/core/replica-set-members/` | PASS |
| REPL-009 | Replication | DBA-REPL-002 | 2 rewrites, both asking about the default heartbeat interval/timeout | +2 (5s/15s, 2s/30s), values differ from the official defaults (2s/10s) | `/docs/manual/core/replica-set-elections/` | PASS |
| REPL-013 | Replication | DBA-REPL-003 | 2 rewrites, both asking about the default read preference | +1 ("determined by the previous query"), clearly contradicts the fact that read preference is a fixed setting | `/docs/manual/core/read-preference/` | PASS |
| REPL-017 | Replication | DBA-REPL-004 | 2 rewrites, both asking about what `j:true` guarantees | +2 (requiring all secondaries to journal, asynchronous backfill), both misinterpret the semantics of `j` (it only guarantees the write-timing on a single node) | `/docs/manual/reference/write-concern/` | PASS |
| SEC-005 | Security | DBA-SEC-001 | 2 rewrites, both asking about the full name and role of SCRAM | +2 (plausible-sounding but fabricated credential-related full names), clearly not the definition of SCRAM | `/docs/manual/core/security-scram/` | PASS |
| SEC-009 | Security | DBA-SEC-002 | 2 rewrites, both asking about access outcomes when "no role is assigned" | +2 (inheriting a deleted role, authorization based on collection creator), neither reflects actual RBAC behavior | `/docs/manual/core/authorization/` | PASS |
| SEC-013 | Security | DBA-SEC-003 | 2 rewrites, both asking about what TLS/SSL protects (data in transit) | +2 (an oplog special case, log files), both confuse transport encryption with at-rest encryption/file permissions | `/docs/manual/core/security-transport-encryption/` | PASS |
| IDX-004 | Indexing | DBA-IDX-001 | 2 rewrites, both asking about the index type created by default on an array field (multikey) | +2 (sparse, wildcard), both require extra syntax to trigger and aren't default behavior | `/docs/manual/core/index-multikey/` | PASS |
| IDX-008 | Indexing | DBA-IDX-002 | 2 rewrites, both asking about the meaning of `COLLSCAN` | +2 (misusing the `_id` index, index intersection), both are other execution-plan scenarios, not COLLSCAN | `/docs/manual/reference/explain-results/` | PASS |
| IDX-011 | Indexing | DBA-IDX-003 | 2 rewrites, both asking about compound index prefix rules; a multiple-choice question, answer_variants correctly omitted | +2 (querying stock alone, skipping item to query location+stock), neither forms a valid prefix | `/docs/manual/core/index-compound/` | PASS |
| IDX-015 | Indexing & Query Perf | DBA-PERF-001 | 2 rewrites, both asking about what it means when `totalDocsExamined` is much larger than `nReturned` | +2 (mistakenly believing this field only appears with COLLSCAN, mistakenly linking it to batch size), both common misconceptions | `/docs/manual/tutorial/analyze-query-plan/` | PASS |
| BKUP-004 | Backup | DBA-BKUP-001 | 2 rewrites, both asking whether `--oplog` can be combined with `--db` | +2 (requires `--gzip` to work, only works for the admin database), both fabricated exceptions | `/docs/database-tools/mongodump/` | PASS |
| BKUP-007 | Backup | DBA-BKUP-002 | 2 rewrites, both asking why the journal and data files must be on the same volume (point-in-time consistency) | +2 (an LVM technical limitation, mistakenly believing it's limited to config servers), neither is the real reason | `/docs/manual/core/replica-set-oplog/` | PASS |
| BKUP-010 | Backup | DBA-BKUP-003 | 2 rewrites, both asking about the risk of an oplog window shorter than the 24-hour target | +2 (mistakenly believing the oplog auto-resizes, mistakenly believing it only affects sharded clusters), both incorrect inferences | `/docs/manual/core/replica-set-oplog/` | PASS |
| SHARD-001 | Sharding | DBA-SHARD-001 | 2 rewrites, both asking what technology to use once vertical scaling has hit its ceiling (Sharding) | +2 (adjusting write concern, adjusting read preference), neither increases cluster capacity | `/docs/manual/core/sharding-introduction/` | PASS |
| SHARD-011 | Sharding | DBA-SHARD-002 | 2 rewrites, both asking about the definition of shard key "cardinality" | +2 (mistaking it for frequency, mistaking it for an index type), both easily confused adjacent concepts, already distinguished in the explanation | `/docs/manual/core/sharding-choose-a-shard-key/` | PASS |
| SHARD-016 | Sharding | DBA-SHARD-003 | 2 rewrites, both asking about the role of `mongos` (query routing) | +2 (mistaking it for a shard's replica set member, mistaking it for performing balancer chunk migrations), both confuse mongos with other components' roles | `/docs/manual/core/sharded-cluster-query-router/` | PASS |
| ADMIN-001 | Server & Cluster Admin | DBA-ADMIN-001 | 2 rewrites, both asking which config file section sets the replica set name (`replication`) | +2 (`sharding`, `operationProfiling`), both real sections that serve a different purpose | `/docs/manual/reference/configuration-options/` | PASS |
| ADMIN-006 | Server & Cluster Admin | DBA-ADMIN-002 | 2 rewrites, both asking which section configures `bindIp`/`port` (`net`) | +2 (`security`, `replication`), both real sections that serve a different purpose | `/docs/manual/reference/configuration-options/` | PASS |
| ADMIN-010 | Server & Cluster Admin | DBA-ADMIN-003 | 2 rewrites, both asking about the recommended rolling upgrade order (secondaries first, then primary) | +2 (based on join order, based on priority value), both common incorrect criteria | `/docs/manual/tutorial/upgrade-revision/` | PASS |
| DIAG-001 | Monitoring & Diagnostics | DBA-PERF-002 | 2 rewrites, both asking what `mongotop` reports (per-collection read/write time) | +2 (mistaking it for lock status, mistaking it for cumulative operation counts), both belong to other tools (currentOp/serverStatus) | `/docs/manual/reference/program/mongotop/` | PASS |
| DIAG-006 | Monitoring & Diagnostics | DBA-PERF-003 | 2 rewrites, both asking about profiler level 1 behavior (logs based on slowms/filter) | +2 (filtering by role, random sampling), both nonexistent profiler mechanisms | `/docs/manual/tutorial/manage-the-database-profiler/` | PASS |
| DIAG-011 | Monitoring & Diagnostics | DBA-PERF-004 | 2 rewrites, both asking about the cause of rising page faults plus increased cache eviction (working set exceeding cache) | +2 (file descriptor limits, log verbosity), both distractors with no causal relationship to this symptom | `/docs/manual/faq/diagnostics/` | PASS |
| DIAG-016 | Monitoring & Diagnostics | DBA-DIAG-001 | 2 rewrites, both asking about the purpose of `db.currentOp()` (listing running operations) | +2 (a list of user roles, a voting configuration), both belong to other commands (usersInfo/rs.conf) | `/docs/manual/reference/method/db.currentOp/` | PASS |
| DIAG-021 | Monitoring & Diagnostics | DBA-DIAG-002 | 2 rewrites, both asking about causes of replication lag (multiple-choice, the 3 correct answers unchanged); answer_variants correctly omitted | +2 (higher priority, `hidden:true`), neither affects oplog apply speed and neither has a causal relationship to lag | `/docs/manual/tutorial/troubleshoot-replica-sets/` | PASS |
| PERF-001 | Performance (legacy) | DBA-PERF-002 | 2 rewrites, both asking about a real-time stats tool (`mongostat`) — **the base question itself is an M1 `PROTOTYPE_ONLY` question; the variant content is deliberately conservative, adding only 1 distractor** | +1 (`mongotop`, with an explicit explanation of the differing stats each tool reports) | None (`source_refs` carries over the base question's empty array, `verification_status` carries over `PROTOTYPE_ONLY`, not upgraded) | PASS (retains its low-confidence tier, per M12 rules) |

## Summary statistics

```text
Pilot question count:      32 (above the M12 minimum requirement of 30)
Coverage of 10 domains:     all 10 have at least one question
All review results PASS:    32 / 32
Semantic drift cases:       0
Answer change cases:        0
Ambiguity cases:            0
Source mismatch cases:      0
PROTOTYPE_ONLY questions:   1 (PERF-001, correctly retained at its low-confidence tier, not upgraded by variation)
```

## Conclusion

All 32 pilot variant entries passed manual review and can safely be handed off
to `app/services/question_variation.py` for runtime selection. No cases were
found that require being sent back for revision.
