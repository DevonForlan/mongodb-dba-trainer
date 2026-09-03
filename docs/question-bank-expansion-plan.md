# Question Bank Gap Analysis & Expansion Plan（V1.1 Phase E/F）

**這份文件只是候選計畫，這一輪沒有實際新增任何題目**。所有數字都是根據
[`course-material-dba-mapping.md`](course-material-dba-mapping.md) 的教材分析結果
反推，不是照套用範例硬湊出來的。

## 1. 現況總覽（165 題）

| 統計面向 | 結果 |
|---|---|
| 題型分布 | single 134（81%）／multiple 31（19%） |
| 難度分布 | easy 42／medium 90／hard 33 |
| `source_type` | official_documentation 145／self-authored 20 |
| `verification_status` | VERIFIED_DOCUMENTATION 145／PROTOTYPE_ONLY 20 |
| Objective 覆蓋 | 31/31（100%，M9 已確認） |
| UNMAPPED 題目 | 0 |

題型與難度分布沒有明顯偏態問題（single/multiple 比例、easy/medium/hard 比例都
合理），不需要為了「調整分布」而生題。

## 2. 先澄清一件事：「Performance 只有 3 題」是誤導性的舊分類殘留，不是真的缺口

`topics.json` 裡有一個標記 `"legacy": true` 的 `PERF-1`（domain 顯示為
`Performance (legacy)`）topic，底下確實只有 3 題。**但這是 M10 Curriculum
Expansion 之前的舊 topic 分類殘留**——`PERF-1` 對應的 objective
（`DBA-PERF-002`/`DBA-IDX-002`/`DBA-PERF-004`）**現在已經有各自更細的新
topic**（`diag-monitoring`、`indexing-query-performance`、
`diag-performance-diagnostics`），這些新 topic 底下的題目其實不少：

| Objective | 新 Topic | 題數 |
|---|---|---|
| DBA-PERF-001（exam_objective，關聯度最高） | indexing-query-performance | **10** |
| DBA-PERF-002 | diag-monitoring | 6 |
| DBA-PERF-003 | diag-profiling | 5 |
| DBA-PERF-004 | diag-performance-diagnostics | 6 |
| DBA-IDX-001/002/003 | IDX-1 + indexing-query-performance | 5/5/5 |

真正的「Indexing & Query Performance」+「Monitoring & Diagnostics」兩個現行
domain 合計 **48 題**，是題庫裡覆蓋最好的兩個領域，不是最少的。**結論：
不建議因為看到「Performance: 3」這個數字就去擴充**——這個數字本身是舊分類
殘留造成的假訊號，實際的 Performance/Indexing 相關 objective 已經有足夠證據
支撐，教材（MDB200 全系列、webcomm 訓練教材的 ESR 原則）雖然也支援這個領域，
但沒有擴充的急迫性。

（如果要處理，比較合適的做法是之後找機會把 `PERF-1` 這個舊 topic 底下的 3
題重新歸類到對應的新 topic，屬於資料整理，不是新增題目——但這不在這次分析的
範圍內，這裡只是記錄下來。）

## 3. 真正的缺口：Domain 層級題數

| Domain | 現有題數 | 相對排序 |
|---|---|---|
| Indexing & Query Performance | 24 | 最多 |
| Monitoring & Diagnostics | 24 | 最多 |
| Replication | 21 | |
| Sharding | 20 | |
| CRUD Operations & Data Modeling | 18 | |
| Security | 16 | |
| Architecture & Fundamentals | 14 | |
| Server & Cluster Administration | 13 | 第二少 |
| **Backup & Restore** | **12** | **最少** |
| ~~Performance (legacy)~~ | ~~3~~ | 舊分類殘留，見上方說明，不計入排序 |

**Backup & Restore（12 題）跟 Server & Cluster Administration（13 題）才是
真正題數最少的兩個 domain**，而且教材對這兩個領域都有實際、具體的支撐材料
（不是「教材很薄弱只好少出題」的情況）。

## 4. 擴充建議（依 Objective 列出，只列有建議變動的項目）

| Domain | Topic | Objective | 現有題數 | 相關教材 | 建議新增 | 優先度 | 理由 |
|---|---|---|---|---|---|---|---|
| Backup & Restore | Logical Backup | DBA-BKUP-001 | 4 | MDB300-05（mongodump/mongorestore、備份方法）、webcomm 訓練教材 | **+3** | **高** | 題數最少的 domain 之一，教材對 `mongodump`/`mongorestore` 的操作細節與考量講得完整，objective 支撐明確（`supporting_documentation`） |
| Backup & Restore | Physical Backup | DBA-BKUP-002 | 4 | MDB300-05（檔案系統備份）、OFS400-04（Ops Manager 備份，需注意 Ops Manager 特定部分不直接採用） | **+3** | **高** | 同上，教材有實際的檔案系統備份流程可參考 |
| Backup & Restore | Point-in-Time Recovery | DBA-BKUP-003 | 4 | MDB300-05（備份計畫概念）、oplog 相關內容（webcomm 訓練教材） | **+2** | 中 | PITR 教材支撐比前兩項稍弱（教材沒有專門講 PITR 機制細節，只有備份計畫的概念性內容），建議新增數量比照少一些 |
| Server & Cluster Administration | Deployment | DBA-ADMIN-001 | 5 | OA630（Secure Configuration）、OA620（Installation & Configuration，Ops Manager 特定部分排除） | **+2** | 中 | 教材以 Ops Manager 部署流程為主，扣除 Ops Manager 特定操作後，可轉譯成核心 DBA 部署概念的素材較少 |
| Server & Cluster Administration | Process & Configuration Management | DBA-ADMIN-002 | 4 | OA630（Secure Configuration 章節） | **+3** | 中 | Secure Configuration 這部分內容跟核心維運設定（非 Ops Manager 專屬）關聯度較高，教材支撐相對紮實 |
| Server & Cluster Administration | Maintenance | DBA-ADMIN-003 | 4 | OFS400-04（Ops Manager Administration：Alerts/Audits/Diagnostic Archives，Ops Manager 特定） | **+1** | 低 | 教材幾乎都是 Ops Manager 特定操作（`NEEDS_CERTIFICATION_VERIFICATION`），可轉譯成核心維運題目的素材有限，建議少量新增或暫緩 |
| Architecture & Fundamentals | Architecture Fundamentals | DBA-ARCH-003 | 4 | MDB100-01、webcomm 訓練教材 | **+2** | 低 | `certification_relevance` 本來就是 `supporting_documentation`（非核心必考），現有 4 題已經是三個 ARCH objective 裡數量正常的範圍，只是順手補一點 |
| Security | Encryption | DBA-SEC-003 | 5 | **OA630（Encryption At Rest 專門章節，內容完整）** | **+3** | 中 | 教材在加密這塊的深度其實超過現有題數反映的程度，值得補強 |
| Sharding | Shard Key Selection | DBA-SHARD-002 | 5 | MDB300-03、MDB300-04（Shard Key Range/Cardinality、moveRange） | **+2** | 低 | Sharding 整體已經是覆蓋不錯的 domain（20 題），這裡只是小幅補強 shard key 選擇的細節 |
| Sharding | Sharded Cluster Components | DBA-SHARD-003 | 5 | MDB300-03（Config Server 等元件）、webcomm 訓練教材 | **+2** | 低 | 同上 |

**合計建議新增：25 題**（165 → **190**）。

**明確不建議擴充的領域**：Indexing & Query Performance、Monitoring &
Diagnostics（已經是覆蓋最好的兩個 domain，見第 2 節）；CRUD Operations &
Data Modeling（18 題，教材支撐這塊的 A 類內容有限——DEV400/DA610 涵蓋
Aggregation/Schema 更深，但都判為 D 類不採用，MDB100 本身對 CRUD 的教材深度
就是現有題庫已經反映的程度，沒有明顯的額外素材）；Replication（21 題，教材
支撐雖然很完整，但題數本來就已經是第三多，沒有急迫缺口）。

## 5. 高價值單一來源：`MongoDB Training_webcomm教育訓練.pptx`

這份公司內部教材橫跨 ARCH/CRUD/IDX/PERF/REPL/SHARD/ADMIN/BKUP 八個
objective 群組，且是**已經針對 DBA 用途整理過**的內容（不是原廠逐字投影片），
如果之後要真的生成新題目，這份教材是效益最高的單一起點——尤其是 Replication
（oplog、選舉、read/write concern、priority/hidden 成員）與 Sharding（shard
key、config server、jumbo chunk）這兩塊的說明深度，跟現有題庫的用語/角度都
可以互相佐證。

## 6. 執行方式建議（給你參考，這次不會直接做）

如果你之後決定要往下做，建議的順序：

1. 先處理 Backup & Restore（+8，最高優先度，教材最集中在單一 MDB300-05
   模組，容易掌握來源）
2. 再處理 Security - Encryption（+3，OA630 的 Encryption At Rest 章節）
3. 再處理 Server & Cluster Administration 裡**非 Ops Manager 特定**的部分（+6）
4. 最後是 Architecture/Sharding 的小幅補強（+8）
5. 每一批新題目都要依照
   [`course-material-dba-mapping.md`](course-material-dba-mapping.md) 的
   Source Integrity 章節標註 `source_type`（`official_training_material` /
   `internal_training_material`，需要先決定是否要新增這兩個 `source_type`
   值），絕對不能標成 `official_exam_question`
6. `NEEDS_CERTIFICATION_VERIFICATION` 的內容（Ops Manager 特定操作、Time
   Series）如果要收錄，`certification_relevance` 要老實標成
   `NEEDS_VERIFICATION`，不能因為教材寫得詳細就升級成 `exam_objective`

## 7. 跟現有題庫既有原則的一致性

延續 M9/M11 已經建立的 provenance 稽核習慣（`docs/question-provenance-audit.md`）：
新題目一律要記錄 `source_type`/`source_refs`/`verification_status`，教材本身
不是「官方考試題目」，只是「官方教育訓練教材」或「內部整理教材」，這個區分
從一開始就要在資料裡標清楚，不要等以後要稽核的時候才發現分不出來。
