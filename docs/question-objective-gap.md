# Question → Objective Mapping（M9）

把 `questions/*.json` 目前的 20 題，逐題對照到 [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json) 的 objective。這一步**沒有改任何題目內容**，純粹分析現況。機器可讀版本在 [`curriculum/question_objective_map.json`](../curriculum/question_objective_map.json)，兩份必須一致（有 pytest 驗證）。

判斷原則：能一眼看出題目在考哪個 objective 就標 **High**；題目橫跨兩個 objective、或 objective 的敘述沒有精準對到題目考的東西，標 **Medium** 並寫 Issue；完全對不上就標 **UNMAPPED**，不硬塞。

## 逐題對照

```text
ARCH-001  (Architecture)
→ DBA-ARCH-002  Storage engines（WiredTiger）
Confidence: High

ARCH-002  (Architecture)
→ DBA-ARCH-001  Document data model
Confidence: High

ARCH-003  (Architecture)
→ DBA-ARCH-003  BSON data types
Confidence: High

REPL-001  (Replication)
→ DBA-REPL-002  Elections & failover（避免選舉平手的投票成員數）
Confidence: High

REPL-002  (Replication)
→ DBA-REPL-003  Read preference
Confidence: High

REPL-003  (Replication)
→ DBA-REPL-002  Elections & failover（觸發選舉的條件）
Confidence: High

REPL-004  (Replication)
→ DBA-REPL-001  Replica set member roles（arbiter 的角色）
Confidence: High

SEC-001  (Security)
→ DBA-SEC-002  Authorization / RBAC
Confidence: Medium
Issue: 題目考的是 db.createUser() 的指令語法本身，DBA-SEC-002 的 objective 敘述講的是
       「實作 RBAC」，兩者不是完全同一件事——建立使用者是 RBAC 的前置步驟，但客觀上
       這題更接近「使用者管理」而不是「角色權限設計」。目前 objective 清單裡沒有
       更精準對應「使用者管理指令」的項目。

SEC-002  (Security)
→ DBA-SEC-002  Authorization / RBAC（內建角色 readWrite）
Confidence: High

SEC-003  (Security)
→ DBA-SEC-001  Authentication mechanisms
Confidence: High

SEC-004  (Security)
→ DBA-SEC-003  Encryption in transit
Confidence: High

IDX-001  (Indexing)
→ DBA-IDX-001  Index type selection（multikey index）
Confidence: High

IDX-002  (Indexing)
→ DBA-IDX-002  explain() 分析執行計畫
Confidence: High

IDX-003  (Indexing)
→ DBA-IDX-003  複合索引欄位順序 / prefix 規則
Confidence: High

BKUP-001  (Backup)
→ DBA-BKUP-001  邏輯備份（mongodump/mongorestore）
Confidence: High

BKUP-002  (Backup)
→ DBA-BKUP-002  檔案系統快照
Confidence: High

BKUP-003  (Backup)
→ DBA-BKUP-003  Point-in-time recovery
Confidence: High

PERF-001  (Performance)
→ DBA-PERF-002  監控工具（mongostat）
Confidence: High

PERF-002  (Performance)
→ DBA-IDX-002  explain() 分析執行計畫（COLLSCAN）
Confidence: Medium
Issue: 這題同時橫跨「explain() 怎麼看」（DBA-IDX-002）跟「效能問題診斷」
       （DBA-PERF-004）兩個 objective，兩個都合理，這裡選了 explain() 這條主線，
       但這其實反映 Indexing 跟 Performance 這兩個 Domain 在官方分類裡本來就
       可能是同一塊（見 certification-objective-map.md 的 Domain 重疊說明）。

PERF-003  (Performance)
→ DBA-PERF-004  常見效能問題診斷
Confidence: High
```

## 統計摘要

- 總題數：**20**
- 對應到 High confidence：**18 題（90%）**
- 對應到 Medium confidence（有 Issue 待釐清）：**2 題（10%）**——SEC-001、PERF-002
- **UNMAPPED：0 題**——目前 20 題全部都能合理對應到至少一個 objective，沒有題目是「完全對不上」的情況。這不代表題庫涵蓋完整（見 [`certification-coverage-gap.md`](certification-coverage-gap.md)），只代表現有題目本身的出題方向沒有偏離目前已知的 objective 範圍。

## 值得注意的現況觀察

1. **20 題全部落在 6 個既有 Domain 裡**（Architecture / Replication / Security / Indexing / Backup / Performance），**完全沒有題目觸及 CRUD、Sharding、Server Administration、Diagnostics & Debugging 這 4 個新確認的 Domain**——尤其 Sharding 是目前唯一有直接證據證實為 `exam_objective` 的缺口，卻是 0 題覆蓋。
2. `DBA-PERF-001`（唯一另一個有官方引用佐證的 exam_objective，Study Guide 編號 "3.1"）目前也是 **0 題直接覆蓋**——PERF-002 雖然碰到 COLLSCAN，但主要考點被歸類在 DBA-IDX-002，不算直接命中 DBA-PERF-001。
3. Medium confidence 的兩題都指向同一個結構性問題：**Indexing 跟 Performance 這兩個 Topic 在官方分類裡的界線可能跟目前專案的切法不一樣**，這點在 migration plan 裡有具體建議。
