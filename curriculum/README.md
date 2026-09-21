# curriculum/

Holds topic definitions for the MongoDB Associate DBA exam outline, one entry per topic, in a format matching the `topics` table in [`database/schema.sql`](../database/schema.sql).

Current contents: `topics.json`, a single array file containing 6 topics (Architecture / Replication / Security / Indexing / Backup / Performance), imported by `app/db/seed.py`.

Format:

```json
{
  "code": "SEC-1",
  "name": "Authentication & Authorization",
  "category": "Security",
  "exam_weight": 15.0,
  "description": "User authentication mechanisms and role/permission design",
  "order_index": 1
}
```

This could be split into one file per topic (e.g. `security-1.json`), or kept as a single `topics.json` array covering the whole outline — that decision is deferred until the import script is implemented in M1, since either approach is straightforward.
