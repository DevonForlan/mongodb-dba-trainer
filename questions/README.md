# questions/

Holds the question bank source files, in a format matching the `questions` table in [`database/schema.sql`](../database/schema.sql). Split by domain:
`architecture.json`, `replication.json`, `security.json`, `indexing.json`, `backup.json`, `performance.json`
(the 6 original files created in M1) plus `crud.json`, `sharding.json`, `server_admin.json`, `monitoring_diagnostics.json`
(4 files added in M11, corresponding to the 4 new domains added in M10), for a current total of **165 questions**.

Actual format (since M11, every question includes provenance fields):

```json
{
  "question_id": "SHARD-001",
  "topic_code": "sharding-fundamentals",
  "objective_id": "DBA-SHARD-001",
  "question_type": "single",
  "question": "...",
  "options": ["...", "...", "...", "..."],
  "correct_answer": [0],
  "explanation": "...",
  "wrong_answer_explanations": {
    "1": "...",
    "2": "...",
    "3": "..."
  },
  "keywords": ["sharding", "scenario"],
  "difficulty": "medium",
  "source": "official_documentation",
  "source_type": "official_documentation",
  "source_refs": ["https://www.mongodb.com/docs/manual/sharding/"],
  "verification_status": "VERIFIED_DOCUMENTATION"
}
```

`question_id` is the human-readable question code, stored after import as `questions.question_code` (internally, the DB still uses `id` as the primary key). `topic_code` maps to `topics.code` (see [`curriculum/topics.json`](../curriculum/topics.json)), and the import script uses it to resolve `topic_id`. In `wrong_answer_explanations`, the key is the option index (as a string) and the value is why that option is wrong; these are shown one by one after the quiz is answered. `question_type` supports `single` (single choice) and `multiple` (multiple choice).

**Provenance fields (added in M11, JSON-only — no corresponding columns in `database/schema.sql`):**

- `objective_id`: maps to the official objective defined in [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json)
- `source_type` / `source_refs`: the type of source the question content is based on, and the actual link(s). New questions are always `official_documentation` plus at least one `www.mongodb.com/docs/...` link; the 20 original questions from M1 are marked `self-authored` with an empty array (an honest label — see [`../docs/question-provenance-audit.md`](../docs/question-provenance-audit.md))
- `verification_status`: one of `VERIFIED_OFFICIAL` / `VERIFIED_DOCUMENTATION` / `NEEDS_VERIFICATION` / `PROTOTYPE_ONLY` / `INSUFFICIENT_SOURCE_EVIDENCE`; any `VERIFIED_*` status must have a non-empty `source_refs` (enforced by `tests/test_question_bank.py`)

When adding a question, also add a corresponding row to `curriculum/question_objective_map.json` (`question_code`/`current_domain`/`current_topic`/`mapped_objective_id`/`confidence`/`issue`) — `tests/test_question_bank.py` checks that the two stay in sync.
