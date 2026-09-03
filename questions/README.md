# questions/

存放題庫來源檔，格式對應 [`database/schema.sql`](../database/schema.sql) 的 `questions` 表。依 domain 分檔：
`architecture.json`、`replication.json`、`security.json`、`indexing.json`、`backup.json`、`performance.json`
（M1 建立的 6 個舊檔）+ `crud.json`、`sharding.json`、`server_admin.json`、`monitoring_diagnostics.json`
（M11 新增的 4 個檔，對應 M10 新增的 4 個 Domain），目前共 **165 題**。

實際格式（M11 起，每題都含 provenance 欄位）：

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

`question_id` 是人類可讀的題目代號，匯入後存成 `questions.question_code`（DB 內部仍以 `id` 當 primary key）。`topic_code` 對應到 `topics.code`（見 [`curriculum/topics.json`](../curriculum/topics.json)），匯入腳本會用它找出 `topic_id`。`wrong_answer_explanations` 的 key 是選項 index（字串），value 是該選項錯誤原因，Quiz 作答後會逐一顯示。`question_type` 支援 `single`（單選）與 `multiple`（複選）。

**Provenance 欄位（M11 新增，只存在 JSON，`database/schema.sql` 沒有對應欄位）：**

- `objective_id`：對應 [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json) 的官方 objective
- `source_type` / `source_refs`：題目內容依據的來源類型與實際連結。新題一律是 `official_documentation` + 至少一個 `www.mongodb.com/docs/...` 連結；M1 建立的 20 題舊題是 `self-authored` + 空陣列（誠實標示，見 [`../docs/question-provenance-audit.md`](../docs/question-provenance-audit.md)）
- `verification_status`：`VERIFIED_OFFICIAL` / `VERIFIED_DOCUMENTATION` / `NEEDS_VERIFICATION` / `PROTOTYPE_ONLY` / `INSUFFICIENT_SOURCE_EVIDENCE` 五選一，`VERIFIED_*` 一定要有非空的 `source_refs`（`tests/test_question_bank.py` 強制驗證）

新增題目時，`curriculum/question_objective_map.json` 也要同步新增一列（`question_code`/`current_domain`/`current_topic`/`mapped_objective_id`/`confidence`/`issue`），`tests/test_question_bank.py` 會檢查兩邊是否一致。
