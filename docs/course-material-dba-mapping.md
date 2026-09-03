# Course Material DBA Relevance Classification & Objective Mapping（V1.1 Phase C/D/G）

依 [`course-material-dba-inventory.md`](course-material-dba-inventory.md) 的盤點結果，
對每個課程模組做 A/B/C/D 分類、對應到現有 31 個 objective、並標註來源可信度。
**分類原則：不因為內容跟 MongoDB 有關就判成 DBA 相關**——DA610/DA640/DEV500/DS110
這類明顯是 Developer/Analyst/Search 專項的教材，即使技術上跟 MongoDB 高度相關，
也判為 C/D，不會拿來擴充 DBA 認證題庫。

## 分類定義（沿用需求原文）

- **A — Certification DBA Relevant**：與現有 31 個 objective 有合理直接關聯
- **B — Practical DBA Relevant**：不一定是 certification objective，但對實務 DBA
  （monitoring/troubleshooting/security/backup/replication/performance/operations）
  有明確價值
- **C — MongoDB General Knowledge**：跟 MongoDB 有關，但不該直接併入 DBA 認證題庫
- **D — Non-DBA / Developer-Focused**：偏 application developer/driver 使用/應用程式
  coding，跟目前 DBA Trainer 目標沒有直接關係

## 分類結果總表

| 課程/檔案 | 分類 | 理由 |
|---|---|---|
| MDB100（全部 4 模組） | **A** | Introduction/Storage-Retrieval/Security 直接對應 ARCH/CRUD/SEC objective，內容是核心 DBA 知識，非開發框架/應用程式導向 |
| MDB200（全部 4 模組，除 04） | **A** | Indexes/Optimization/Monitoring/Profiling 直接對應 IDX/PERF/DIAG objective |
| MDB200-04（Atlas Search/Vector Search） | **C** | Atlas 特定搜尋功能，不在現有 31 個 objective 範圍內，屬於 MongoDB 一般知識而非 DBA 認證核心 |
| MDB300（全部 5 模組） | **A** | Replication/Sharding/Backup 直接對應 REPL/SHARD/BKUP objective，是 DBA 核心知識 |
| OFS400-02, 03（Ops Manager 使用者/叢集/監控） | **B** | 監控/安全概念本身有價值（對應 SEC/PERF/DIAG），但是透過 **Ops Manager 這個獨立產品**操作，Ops Manager 本身是否在 MongoDB Associate DBA 考試範圍內**沒有把握**，標記 `NEEDS_CERTIFICATION_VERIFICATION`（見下方） |
| OFS400-01（Ops Manager 介紹/Agent 安裝） | **B**，標記 `PRACTICAL_ONLY` | 純 Ops Manager 產品操作流程，跟核心 mongod/mongosh DBA 技能關係較遠，判為實務相關但不建議直接當 certification 題目 |
| OFS400-04（LDAP/OIDC、Backup、Ops Manager 管理） | **B**（Backup 部分可視為 **A** 的輔助佐證） | Backup/Restore 概念佐證 BKUP objective 有價值；LDAP/OIDC/Diagnostic Archives 屬於 Ops Manager 特定管理功能，標記 `PRACTICAL_ONLY` |
| OA630（Self-Hosted Security，全部） | **A/B 混合** | Access Control/Encryption At Rest/Auditing/Secure Configuration 直接對應 SEC objective（**A**）；Network Hardening/Migrating to Automation 是實務加固作業但非考試核心概念（**B**） |
| OA620（Ops Manager Sizing/Install/Config） | **B**，標記 `PRACTICAL_ONLY` | 完全是 Ops Manager 產品部署細節（Oplog Store/Blockstore/Filestore、HTTPS/TLS 設定流程），實務上對「維運 MongoDB 叢集」有價值，但不建議當作認證題庫內容——這是產品操作手冊性質，不是 DBA 概念知識 |
| `MongoDB Training_webcomm教育訓練.pptx` | **A（高價值）** | 見下方專節說明——內容橫跨 CRUD/Schema/Index/Replication/Sharding/Ops，且已經是**針對 DBA 用途整理過**的教材，不是原始廠商投影片的逐字複製 |
| `DBA考試範圍.jpg` | 不分類（元資料） | 這是組織自己的標註，不是教材內容本身，只作為佐證參考，不會被當成「教材來源」引用進任何題目 |
| DEV400（全部 4 模組） | **D** | 標題與內文皆明確以「開發者要如何在應用程式裡有效使用 MongoDB」為框架（Array Query/Update 技巧、Aggregation 給應用程式用、Schema Design Patterns 給開發者建模用）；`DBA考試範圍.jpg` 也把 DEV400 標成「輔助」而非核心，與此分類一致 |
| DEV500 | **D** | Data Modeling & Schema Design，同樣是開發者建模教材 |
| DA610（Advanced Queries and Data Processing） | **D** | 「用程式碼產生 Query/Pipeline」「List Comprehension」是應用程式開發技能，不是 DBA 維運技能 |
| DA640（Application Optimization） | **D** | 明確是「Python 應用程式效能調校工作坊」，用 Test Harness 測試應用程式吞吐量，是應用開發效能優化，不是資料庫維運 |
| DS110（Atlas Search and Vector Search，全部 4 模組） | **C** | Atlas Search/Vector Search 是搜尋/AI 應用專項技能，跟現有 31 個 DBA objective 沒有對應，也不是「維運」範疇（比較像加值功能的應用開發） |
| `申請 MongoDB Atlas 雲端服務相關步驟.pdf` | 不分類（操作指南） | 純簽署 Atlas 帳號 + 安裝用戶端工具的步驟，沒有概念性內容可分類 |
| `題庫/必考.doc` | 無法分類 | 見 inventory 文件的「無法解析」清單，沒有讀取內容 |

## 對應到現有 31 個 Objective

**優先沿用現有 objective ID，沒有新增任何 objective**（依指示：不為了塞教材而新增
certification objective）。以下只列出「教材真的有支援」的 objective；沒列出的
objective（例如 `DBA-CRUD-003` Aggregation）不代表教材完全沒有沾到邊，而是教材
內容主要落在 Developer 分類（DA610/DEV400-02 都有 Aggregation，但都判為 D），
沒有 A 類教材直接佐證。

| Objective | Domain / Topic | 支援的 A 類教材 | 備註 |
|---|---|---|---|
| DBA-ARCH-001/002/003 | Architecture & Fundamentals | MDB100-01、webcomm 訓練教材 | |
| DBA-CRUD-001 | CRUD | MDB100-02、MDB100-03、webcomm 訓練教材 | |
| DBA-CRUD-002 | Data Modeling | webcomm 訓練教材（正規化/反正規化） | DEV400-03/DEV500 也有但判為 D，不採用 |
| DBA-IDX-001/002/003 | Indexing | MDB200-01、MDB200-02、webcomm 訓練教材（ESR 原則、Compound Index） | |
| DBA-PERF-001 | Query & Index Performance | MDB200-02（Indexing Design Fundamentals）、webcomm 訓練教材 | |
| DBA-PERF-002/003/004 | Monitoring / Profiling / Performance Diagnostics | MDB200-03、OFS400-03（Ops Manager 監控概念可佐證但工具本身是 B 類） | |
| DBA-REPL-001/002/003/004 | Replication 全系列 | MDB300-01、MDB300-02、webcomm 訓練教材（oplog、選舉、read/write concern、priority/hidden） | 教材對 Replication 的支援**非常完整**，含 RAFT 選舉機制、Arbiter、Durability 等進階細節 |
| DBA-SHARD-001/002/003 | Sharding 全系列 | MDB300-03、MDB300-04、webcomm 訓練教材（shard key、config server、jumbo chunk、資料平衡） | 同樣支援完整 |
| DBA-SEC-001/002/003 | Authentication/Authorization/Encryption | MDB100-04、OA630（Access Control、Encryption At Rest、Auditing、Secure Configuration） | OA630 的 Full version 對 Encryption/Auditing 有比現有題庫更深入的內容 |
| DBA-BKUP-001/002/003 | Logical/Physical Backup、PITR | MDB300-05（mongodump/mongorestore、備份方法、檔案系統備份）、webcomm 訓練教材（Backup Stores） | 這是目前題庫最小的 domain（12 題），教材支援卻相對完整——見擴充計畫 |
| DBA-ADMIN-001/002/003 | Deployment / Process & Config / Maintenance | OA630（Secure Configuration、Migrating to Automation）、OFS400（Ops Manager Administration，需標 NEEDS_CERTIFICATION_VERIFICATION 的部分除外） | 部分教材是 Ops Manager 特定操作，只採用「概念可轉移到核心 DBA 維運」的部分 |
| DBA-DIAG-001/002 | Diagnostic Commands / Troubleshooting | MDB200-03（Database Profiler、Causes of Slow Operations）、webcomm 訓練教材 | |

### PRACTICAL_ONLY / NEEDS_CERTIFICATION_VERIFICATION 清單

以下教材內容有實務價值，但**沒有把握**它們是否在 MongoDB Associate DBA 官方考試
範圍內，依指示標註而不是自行宣稱是官方考試內容：

- **Ops Manager 產品本身的操作細節**（OFS400 全系列、OA620 全系列、OA630 的
  Migrating to Automation）——`NEEDS_CERTIFICATION_VERIFICATION`。Ops Manager
  是一個獨立的企業版管理產品，MongoDB Associate DBA 認證（面向核心 mongod/
  mongosh 維運技能）是否涵蓋 Ops Manager 操作細節，需要對照官方 Study Guide
  確認（M9/M15 的官方來源調查已經確認 MongoDB 不公開完整的 Domain 配分比重，
  這裡延續同樣的保守標註原則）。
- **DEV400-04 Time Series**——`NEEDS_CERTIFICATION_VERIFICATION`。目前 31 個
  objective 完全沒有 Time Series 相關項目，不確定這是「現有 objective 集合
  之外的新知識點」還是「確實不在考試範圍」，需要人工確認官方 Study Guide 是否
  已經涵蓋此主題。
- **LDAP（OFS400-04 明確標示 deprecated）**——`PRACTICAL_ONLY`。這是教材自己
  標示的過時功能，收錄進題庫時要清楚標明是舊版行為，不能當作現行最佳實務。

## 教材與官方文件的一致性檢查

**沒有發現教材內容與 MongoDB 官方文件/我既有的 MongoDB 知識有直接衝突**——
本次盤點主要透過「Topics we cover」投影片與抽樣內容判讀，**不是逐字逐頁核對
每一份教材對照官方文件**，所以「沒發現衝突」不等於「保證沒有衝突」，只是抽樣
沒看到。以下兩點值得留意，但**不是衝突**，是版本相關的中性觀察：

- OFS400-04 明確把 LDAP 標示為「deprecated」，這跟 MongoDB 官方近期文件的
  方向（轉向 OIDC）一致，不是衝突。
- 教材投影片有版本標示（例如 `Release: 20251219`、`Release: 20251121`），
  顯示這批教材相對新（2025 年底），跟現有題庫的 `source_type` 標註方式一樣，
  未來收錄進題庫時應該保留這個時間標記，因為 MongoDB 的行為會隨版本演進。

如果之後實際把教材內容轉成題目時，發現任何一題的內容跟官方文件確實衝突，
必須標記 `COURSE_MATERIAL_CONFLICT` 並優先讓你知道，不會自行決定要用哪一個
版本的說法（依你的指示）。

## 來源標註原則（Source Integrity，回應 Phase G）

**未來如果把這批教材轉成題目，`source_type`/`source_refs` 絕對不能標成
「MongoDB official exam question」**——這批教材是 MongoDB 官方的**教育訓練
教材**（instructor-led training materials），不是官方考試題目，也不是
`certification_objectives.json` 那種可驗證的官方考試大綱文件。建議的
`source_type` 分類（沿用現有題庫已經在用的分類邏輯，見
`docs/question-provenance-audit.md`）：

| 情境 | 建議 `source_type` |
|---|---|
| 概念直接來自 MongoDB 官方教育訓練教材（MDB100/200/300、OA630 等 A 類教材） | `official_training_material`（新分類值，需要在題庫 schema 的合法值清單裡新增，不是新增 objective，只是新增一個 source_type 標籤） |
| 概念來自公司內部整理的 `webcomm教育訓練.pptx` | `internal_training_material` |
| 兩者皆非、需要人工再確認是否有官方佐證 | 沿用現有的 `NEEDS_VERIFICATION` |

（這兩個新的 `source_type` 值目前**還沒有**加進 schema 或程式碼，只是這裡先
提出建議命名，實際新增與否等你看完擴充計畫、決定要不要往下做題目生成再說。）
