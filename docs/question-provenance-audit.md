# Question Provenance Audit（M11 第一步）

在 M11 新增任何題目之前，先誠實盤點現有 20 題（M1 建立的 prototype 題庫）的來源可信度。
這份稽核**不是**重新判斷題目對不對（M9 的 [`question-objective-gap.md`](question-objective-gap.md) 已經做過 objective 對應），
而是回答一個更基本的問題：**這些題目的內容是根據什麼來源寫出來的？**

## 結論（先講重點）

**現有 20 題全部標記為 `PROTOTYPE_ONLY`。** 這 20 題是 M1（`app/db/seed.py` 建立初期）由開發者
自行撰寫（`questions/*.json` 裡 `source` 欄位全部是 `"self-authored"`），**沒有任何一題附帶
可查證的官方文件連結**。技術內容經人工覆核，大方向與 MongoDB 官方行為一致，但這份稽核的立場是：
「沒有引用來源」跟「內容正確」是兩件事，不能因為內容大致正確就假裝它是「已驗證的官方題」。
M11 新增的題目會用更嚴謹的 `source_refs` + `verification_status` 標準（見
[`question-source-index.md`](question-source-index.md)），這 20 題舊題**維持原樣、不重寫**，
只在這份文件裡誠實記錄現況。

## 逐題稽核

| question_id | domain | topic | objective_id | current source | source_type | verification_status | issue |
|---|---|---|---|---|---|---|---|
| ARCH-001 | Architecture | Architecture Fundamentals | DBA-ARCH-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs；WiredTiger 為預設引擎的說法正確，但沒有引用官方文件版本號佐證 |
| ARCH-002 | Architecture | Architecture Fundamentals | DBA-ARCH-001 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| ARCH-003 | Architecture | Architecture Fundamentals | DBA-ARCH-003 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| REPL-001 | Replication | Replication | DBA-REPL-002 | self-authored | none | PROTOTYPE_ONLY | 「至少 3 個投票成員」是業界慣例但無官方文件逐字引用 |
| REPL-002 | Replication | Replication | DBA-REPL-003 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| REPL-003 | Replication | Replication | DBA-REPL-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| REPL-004 | Replication | Replication | DBA-REPL-001 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| SEC-001 | Security | Security | DBA-SEC-002 | self-authored | none | PROTOTYPE_ONLY | M9 已標記 Medium confidence（題目考指令語法，objective 講 RBAC 設計），provenance 上再加一層：也沒有 source_refs |
| SEC-002 | Security | Security | DBA-SEC-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| SEC-003 | Security | Security | DBA-SEC-001 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| SEC-004 | Security | Security | DBA-SEC-003 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| IDX-001 | Indexing | Indexing | DBA-IDX-001 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| IDX-002 | Indexing | Indexing | DBA-IDX-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| IDX-003 | Indexing | Indexing | DBA-IDX-003 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| BKUP-001 | Backup | Backup & Restore | DBA-BKUP-001 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| BKUP-002 | Backup | Backup & Restore | DBA-BKUP-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| BKUP-003 | Backup | Backup & Restore | DBA-BKUP-003 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| PERF-001 | Performance | Performance | DBA-PERF-002 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |
| PERF-002 | Performance | Performance | DBA-IDX-002 | self-authored | none | PROTOTYPE_ONLY | M9 已標記 Medium confidence（橫跨 IDX-002/PERF-004），provenance 上也沒有 source_refs |
| PERF-003 | Performance | Performance | DBA-PERF-004 | self-authored | none | PROTOTYPE_ONLY | 無 source_refs |

## 統計摘要

```text
Total audited:          20
VERIFIED_OFFICIAL:      0
VERIFIED_DOCUMENTATION: 0
NEEDS_VERIFICATION:     0
PROTOTYPE_ONLY:         20  (100%)
```

## 對 M11 的影響

1. **不回溯修改這 20 題**——它們仍然是使用者現有 quiz history / mistake_book 的資料來源，M11「不重寫現有題目內容」（沿用 M10 的 backward compatibility 原則）。
2. **新增的題目一律要有 `source_refs`**，並且 `source_type` 只能是 MongoDB 官方來源（`official_documentation` / `official_manual` / `official_university_course`），禁止 `exam_dump` / `unknown` 等來源類型，見 [`certification-sources.md`](certification-sources.md) 已經建立的排除清單（Exam dump、Quizlet、Reddit 猜題等）。
3. 舊 20 題的 `PROTOTYPE_ONLY` 狀態會被寫進 `curriculum/question_objective_map.json`（新增 `verification_status` 欄位），讓 `tests/test_question_bank.py` 可以對新舊題目一起做合法性檢查，但不對舊題強制要求 `source_refs` 非空（見該測試檔案的規則說明）。
