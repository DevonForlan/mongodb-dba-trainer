# Certification Coverage Gap（M9 建立 → M10 重新驗證 → **M11 大幅更新**）

以 [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json) 的 31 個 objective 為基準，對照 `questions/*.json`（現在每題自帶 `objective_id`）與 [`curriculum/question_objective_map.json`](../curriculum/question_objective_map.json) 算出來的 objective 覆蓋率。數字由 `app/services/curriculum.py` 的 `compute_domain_coverage()` / `compute_overall_coverage()` 計算，並有 `tests/test_curriculum.py` / `tests/test_question_bank.py` 驗證。

## M11 更新摘要

M11（Question Bank Expansion）把題庫從 20 題擴充到 **165 題**，新增的 145 題全部來自 MongoDB 官方文件（`www.mongodb.com/docs/manual/...`），逐題附 `source_refs`／`verification_status`。**Objective Coverage 從 M9/M10 的 17/31（54.8%）提升到 31/31（100%）**——31 個官方 objective 現在全部至少有題目覆蓋，兩個唯一確認的 `exam_objective`（`DBA-SHARD-001`、`DBA-PERF-001`）各有 10 題，遠超過 8-12 題的最低要求。舊有 20 題（M1 prototype，`verification_status: PROTOTYPE_ONLY`）維持原樣未被重寫，只補上 provenance 欄位。

## 總覽

```text
Total Questions:       165  (M1 prototype: 20 / M11 official-documentation-sourced: 145)
Official Objectives:   31
Covered Objectives:    31
Objective Coverage:    100.0%
Uncovered Objectives:  0
```

## 每個 Objective 的題數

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
DBA-PERF-001   10   exam_objective          ← 唯二確認的 exam_objective 之一，M9/M10 時 0 題，M11 補到 10 題
DBA-PERF-002    6   NEEDS_VERIFICATION
DBA-PERF-003    5   official_learning_path
DBA-PERF-004    6   NEEDS_VERIFICATION
DBA-REPL-001    5   official_learning_path
DBA-REPL-002    6   official_learning_path
DBA-REPL-003    5   supporting_documentation
DBA-REPL-004    5   supporting_documentation   ← M9/M10 時 0 題，M11 補到 5 題
DBA-SHARD-001  10   exam_objective          ← 唯二確認的 exam_objective 之一，M9/M10 時 0 題，M11 補到 10 題
DBA-SHARD-002   5   NEEDS_VERIFICATION      ← M9/M10 時 0 題
DBA-SHARD-003   5   NEEDS_VERIFICATION      ← M9/M10 時 0 題
DBA-SEC-001     5   official_learning_path
DBA-SEC-002     6   official_learning_path
DBA-SEC-003     5   supporting_documentation
DBA-BKUP-001    4   supporting_documentation
DBA-BKUP-002    4   supporting_documentation
DBA-BKUP-003    4   supporting_documentation
DBA-ADMIN-001   5   official_learning_path  ← M9/M10 時 0 題
DBA-ADMIN-002   4   NEEDS_VERIFICATION      ← M9/M10 時 0 題
DBA-ADMIN-003   4   NEEDS_VERIFICATION      ← M9/M10 時 0 題
DBA-DIAG-001    5   official_learning_path  ← M9/M10 時 0 題
DBA-DIAG-002    4   NEEDS_VERIFICATION      ← M9/M10 時 0 題
```

最低題數要求（M11 規則：一般 objective ≥3 題、`exam_objective` ≥8 題）**全部滿足**，見 `tests/test_question_bank.py::test_every_objective_has_at_least_the_minimum_questions`。沒有任何 objective 需要標記 `INSUFFICIENT_SOURCE_EVIDENCE`——6 個新增 research agent 全部回報：所指派的每個 objective 都找得到足夠的官方文件依據。

## 每個 Domain 的題數

```text
Indexing & Query Performance      24   (IDX-1 舊 topic 12 題 + indexing-query-performance 新 topic 12 題)
Monitoring & Diagnostics          24
Replication                       21
Sharding                          20
CRUD Operations & Data Modeling   18
Security                          16
Architecture                      14
Server & Cluster Administration   13
Backup                            12
Performance (legacy)               3   ← 刻意維持原樣，見下方說明
```

**Performance（legacy）維持 3 題不變**：M10 的設計決定是新題一律指向新的細分 topic（例如 Monitoring & Diagnostics domain 底下的 `diag-monitoring` 等），不再往 legacy `PERF-1` topic 加題，理由見 [`curriculum-migration-plan.md`](curriculum-migration-plan.md)「M10 執行結果」一節。10 個 Domain **全部至少有題目**（`tests/test_question_bank.py::test_every_domain_has_at_least_one_question`），沒有出現「Domain/Topic 存在但整個 Domain 0 題」的情況。

## Certification Relevance 分級的覆蓋率

```text
exam_objective:            2/2    objectives covered (100%)   — DBA-SHARD-001, DBA-PERF-001
official_learning_path:   12/12   objectives covered (100%)
supporting_documentation:  8/8    objectives covered (100%)
NEEDS_VERIFICATION:        9/9    objectives covered (100%)
```

## 舊 20 題 Provenance（不變）

M1 建立的 20 題維持 `verification_status: PROTOTYPE_ONLY`（`source_type: self-authored`、`source_refs: []`），完整稽核見 [`question-provenance-audit.md`](question-provenance-audit.md)。M11 沒有重寫這 20 題的任何內容，只補上 `objective_id`/`source_type`/`source_refs`/`verification_status` 四個 provenance 欄位。

## 新增 145 題的來源

全部 145 題 `verification_status: VERIFIED_DOCUMENTATION`，`source_type: official_documentation`，`source_refs` 指向實際讀取過的 `www.mongodb.com/docs/manual/...` 官方文件頁面。逐 objective 的來源清單見 [`question-source-index.md`](question-source-index.md)。**沒有使用 exam dump、Quizlet、Reddit、或任何未知來源**（`tests/test_question_bank.py::test_sources_are_official_mongodb_domains_only` 強制驗證）。
