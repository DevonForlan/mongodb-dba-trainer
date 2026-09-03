# Certification Objective Map（M9）

這份文件是 `MongoDB Associate Database Administrator` 認證的 `Domain → Topic → Objective → Subtopic` 正式對照，機器可讀版本在 [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json)，兩份文件內容必須一致（有 pytest 驗證）。

**在讀這份文件之前，請先讀 [`certification-sources.md`](certification-sources.md)。** 這份 mapping 不是官方 Study Guide 的逐字轉錄——調查過程中 `learn.mongodb.com`（官方 Study Guide 實際內容所在地）是 JavaScript 渲染的網站，這次可用的工具讀不到它的實際內容，只能讀到頁面標題。這份 mapping 是根據少數幾個讀得到內容的官方頁面、官方論壇裡的員工/考生引用、以及非官方來源的交叉比對，盡力重建出來的版本。

## 三層來源可信度（每個 Objective 都必須標一個）

這是 M9 的核心規則，不能混淆：

| `certification_relevance` | 意思 | 範例 |
|---|---|---|
| `exam_objective` | 有直接證據（官方頁面原文，或考生／員工在官方論壇上明確引用 Study Guide 的編號與文字）證實這是正式考試會考的 objective | Sharding 的 "1.4 Identify the function of sharding" |
| `official_learning_path` | 官方頁面或官方推薦的 MongoDB University 課程（M001/M103/M201/M310/M312）有教，但沒有直接證據證實「這一定會考」 | CRUD、Aggregation、RBAC |
| `supporting_documentation` | 屬於 MongoDB 標準文件會教的知識、DBA 實務上一定要懂，但既不是官方確認的考試 objective，也沒有明確的 Learning Path 課程對應 | explain() 的用法細節、oplog 的實際運作機制 |
| `NEEDS_VERIFICATION` | 沒有找到足夠證據支持前三者中任何一個，純粹是「這個主題很可能重要」的合理推測 | 大部分細部 subtopic |

**規則（重複一次，因為很重要）**：MongoDB University 有教，不代表「考試一定會考」。禁止把 `official_learning_path` 直接升級成 `exam_objective`。

---

## Domain 總覽

這次調查後，建議把目前專案的 **6 個 Domain 擴充到 10 個**。前 6 個是目前 `curriculum/topics.json` 已有的，後 4 個是這次調查發現、但目前完全沒有對應題目/主題的缺口。

| # | Domain | 目前專案狀態 | Objective 數 | 最高信心等級 |
|---|---|---|---|---|
| 1 | Architecture & Fundamentals | 已有（`ARCH-1`） | 3 | official_learning_path |
| 2 | CRUD Operations & Data Modeling | **缺** | 3 | official_learning_path |
| 3 | Indexing & Query Performance | 已有（`IDX-1`，但官方把 Indexing 跟 Performance 當同一個大主題） | 3 | official_learning_path |
| 4 | Monitoring & Diagnostics | 目前併在 `PERF-1` 底下，官方可能是獨立主題 | 3 | official_learning_path |
| 5 | Replication | 已有（`REPL-1`） | 4 | official_learning_path |
| 6 | Sharding | **缺，且是目前確信度最高的缺口** | 3 | **exam_objective**（唯一直接證實的） |
| 7 | Security | 已有（`SEC-1`） | 3 | official_learning_path |
| 8 | Backup & Restore | 已有（`BKUP-1`） | 3 | supporting_documentation |
| 9 | Server & Cluster Administration | **缺** | 3 | official_learning_path |
| 10 | Diagnostics & Debugging | **缺**（跟 #4 有重疊，見下方說明） | 2 | official_learning_path |

**總計：10 個 Domain、約 16 個 Topic、31 個 Objective。**

> 為什麼是「約」16 個 Topic：每個 Objective 底下的 `topic` 欄位不是每個都唯一（例如 Backup & Restore 底下有 3 個不同 topic），實際 topic 數以 `curriculum/certification_objectives.json` 裡出現的相異 `(domain, topic)` 組合為準。

### 關於 Domain #4 與 #10 的重疊說明

「Monitoring & Diagnostics」（官方 professional-certification 頁面提到 "monitoring"）跟「Diagnostics & Debugging」（2019 論壇貼文提到的 M312 課程名稱）**可能其實是同一塊內容被兩個不同來源用不同名字稱呼**，也可能是兩塊不同內容。這次調查無法確定，所以刻意保留成兩個候選 Domain、都標 `NEEDS_VERIFICATION` 的合併可能性，而不是自己猜一個答案合併掉。這件事也寫進了 [`curriculum-migration-plan.md`](curriculum-migration-plan.md)。

---

## 完整 Domain → Topic → Objective 樹狀圖

```text
Certification: MongoDB Associate Database Administrator
│
├── Domain: Architecture & Fundamentals                          [existing: ARCH-1]
│   └── Topic: Architecture Fundamentals
│       ├── DBA-ARCH-001  Document data model（BSON/collection/flexible schema）      [official_learning_path]
│       ├── DBA-ARCH-002  Storage engines（WiredTiger）                              [NEEDS_VERIFICATION]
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
│   │   ├── DBA-IDX-002  explain() 分析執行計畫                                        [supporting_documentation]
│   │   └── DBA-IDX-003  複合索引欄位順序 / prefix 規則                                 [NEEDS_VERIFICATION]
│   └── Topic: Query & Index Performance
│       └── DBA-PERF-001  Index/query performance（官方引用編號 "3.1"）                [**exam_objective**]
│
├── Domain: Monitoring & Diagnostics                              [目前併在 PERF-1 底下]
│   ├── Topic: Monitoring
│   │   └── DBA-PERF-002  監控工具（mongostat/mongotop/serverStatus）                  [NEEDS_VERIFICATION]
│   ├── Topic: Profiling
│   │   └── DBA-PERF-003  Database profiler                                           [official_learning_path]
│   └── Topic: Performance Diagnostics
│       └── DBA-PERF-004  常見效能問題診斷                                             [NEEDS_VERIFICATION]
│
├── Domain: Replication                                           [existing: REPL-1]
│   ├── Topic: Replica Set Architecture
│   │   └── DBA-REPL-001  成員角色（Primary/Secondary/Arbiter）                        [official_learning_path]
│   ├── Topic: Elections & Failover
│   │   └── DBA-REPL-002  選舉與 failover                                             [official_learning_path]
│   └── Topic: Read/Write Semantics
│       ├── DBA-REPL-003  Read preference                                            [supporting_documentation]
│       └── DBA-REPL-004  Write concern                                              [supporting_documentation]
│
├── Domain: Sharding                                              [MISSING from curriculum — 最高信心缺口]
│   ├── Topic: Sharding Fundamentals
│   │   └── DBA-SHARD-001  Sharding 的作用（官方引用編號 "1.4"）                        [**exam_objective**]
│   ├── Topic: Shard Key Selection
│   │   └── DBA-SHARD-002  Shard key 選擇                                             [NEEDS_VERIFICATION]
│   └── Topic: Sharded Cluster Components
│       └── DBA-SHARD-003  mongos / config server / shard                            [NEEDS_VERIFICATION]
│
├── Domain: Security                                              [existing: SEC-1]
│   ├── Topic: Authentication
│   │   └── DBA-SEC-001  驗證機制（SCRAM/x.509/LDAP）                                  [official_learning_path]
│   ├── Topic: Authorization
│   │   └── DBA-SEC-002  RBAC                                                         [official_learning_path]
│   └── Topic: Encryption
│       └── DBA-SEC-003  傳輸加密 / 靜態加密                                            [supporting_documentation]
│
├── Domain: Backup & Restore                                      [existing: BKUP-1]
│   ├── Topic: Logical Backup
│   │   └── DBA-BKUP-001  mongodump/mongorestore                                      [supporting_documentation]
│   ├── Topic: Physical Backup
│   │   └── DBA-BKUP-002  檔案系統快照                                                 [supporting_documentation]
│   └── Topic: Point-in-Time Recovery
│       └── DBA-BKUP-003  快照 + oplog                                                [supporting_documentation]
│
├── Domain: Server & Cluster Administration                       [MISSING from curriculum]
│   ├── Topic: Deployment
│   │   └── DBA-ADMIN-001  部署與設定 MongoDB 實例/replica set                          [official_learning_path]
│   ├── Topic: Process & Configuration Management
│   │   └── DBA-ADMIN-002  行程與設定檔管理                                             [NEEDS_VERIFICATION]
│   └── Topic: Maintenance
│       └── DBA-ADMIN-003  版本升級與維護                                              [NEEDS_VERIFICATION]
│
└── Domain: Diagnostics & Debugging                               [MISSING from curriculum，可能與 Monitoring 重疊]
    ├── Topic: Diagnostic Commands
    │   └── DBA-DIAG-001  診斷指令（currentOp/serverStatus/log）                        [official_learning_path]
    └── Topic: Troubleshooting
        └── DBA-DIAG-002  常見維運問題排查                                              [NEEDS_VERIFICATION]
```

---

## Official Objective → 目前專案 Domain/Topic 對照

依照使用者要求的格式（`Official Objective → Current Project Domain → Current Topic`），只列出**目前專案已有題目**、或**已確認為新缺口**的部分：

```text
DBA-ARCH-*        → Architecture (Domain)     → Architecture Fundamentals (Topic)     [已有題目]
DBA-CRUD-*        → （尚無對應 Domain）                                                [新缺口，見 migration plan]
DBA-IDX-001~003   → Indexing (Domain)         → Indexing (Topic)                      [已有題目]
DBA-PERF-001      → Indexing (Domain，暫定)    → Performance (Topic，暫定)              [已有題目，但官方編號顯示這其實可能該併入 Indexing]
DBA-PERF-002~004  → Performance (Domain)      → Performance (Topic)                   [已有題目，但監控/診斷細節官方定位不明]
DBA-REPL-*        → Replication (Domain)      → Replication (Topic)                   [已有題目]
DBA-SHARD-*       → （尚無對應 Domain）                                                [新缺口，且是最高信心的 exam_objective 缺口]
DBA-SEC-*         → Security (Domain)         → Security (Topic)                      [已有題目]
DBA-BKUP-*        → Backup (Domain)           → Backup & Restore (Topic)              [已有題目]
DBA-ADMIN-*       → （尚無對應 Domain）                                                [新缺口]
DBA-DIAG-*        → （尚無對應 Domain，或併入 Performance）                             [新缺口]
```

不確定/矛盾的地方（例如 `DBA-PERF-001` 究竟該算 Indexing 底下還是自己獨立）沒有硬塞一個答案，維持標注「暫定」，實際重構建議見 [`curriculum-migration-plan.md`](curriculum-migration-plan.md)。
