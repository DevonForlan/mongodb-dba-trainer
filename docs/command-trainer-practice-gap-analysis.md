# Command Trainer → Practice Coverage Gap Analysis（V1.1 Practice Flow Improvement）

這份文件檢查目前 30 個 Command Trainer scenario（`command_trainer/*.json`）裡的知識點，
是否有重要 DBA 概念在目前 200 題 Certification Practice Bank 裡沒有涵蓋。**目的不是把
Command Trainer 機械搬進 Practice**，而是找出真正的缺口，只對缺口新增題目。

## 分類定義

- **A — Already Covered in Practice**：Practice 題庫已經有等效或更深入的題目測同一個概念，不新增。
- **B — Missing + Certification Relevant**：目前 Practice 沒有涵蓋，且屬於既有 31 個
  certification objective 範圍內，值得新增。
- **C — Practical DBA Only**：只適合留在 Command Trainer / Labs / Incident，不屬於
  certification 範疇（例如 Ops Manager 特定操作）。
- **D — Duplicate / Low Value**：技術上「沒有」逐字被涵蓋，但跟現有題目太相似（同一個指令家族的
  機械變體）或本身太瑣碎（純粹唯讀列舉指令），新增的邊際價值太低，不值得為此單獨出題。

## 判定方法

對每個 scenario，先看它的 `category`/`command_type`/`key_parameters`，找出核心概念，再用
關鍵字比對 + 人工閱讀既有 200 題的方式，確認 Practice 題庫是否已經測過同一個判斷點（不是只
比對指令字面，而是比對「這一題到底在測什麼判斷」）。

## 全部 30 個 Scenario 分類

| Scenario ID | Category | Concept | Practice Coverage | Certification Relevance | Classification | Mapped Objective | Recommended Action |
|---|---|---|---|---|---|---|---|
| CMD-REPL-001 | Replica Set | `rs.status()` 判斷 Primary/Secondary/health | 無對應題目（既有題目測 election/priority，不測基本監控指令辨識） | Yes（DBA-REPL-002 監控/failover 相關） | **B** | DBA-REPL-002 | 併入新題 REPL-022（與 CMD-REPL-002 合併出題） |
| CMD-REPL-002 | Replica Set | 解讀 `rs.status()` 裡 `health:0` = 無法連線 | 無對應題目 | Yes | **B** | DBA-REPL-002 | 新增 **REPL-022** |
| CMD-REPL-003 | Replica Set | `rs.stepDown()` 維護前安全降級 Primary | REPL-010（`rs.stepDown(120)` + `secondaryCatchUpPeriodSecs` 情境題，涵蓋更深） | Yes | **A** | DBA-REPL-002 | 不新增 |
| CMD-REPL-004 | Replica Set | `rs.reconfig()` 調高成員 priority | REPL-003/006/007 已測 priority 概念 | Yes | **A** | DBA-REPL-001/002 | 不新增 |
| CMD-REPL-005 | Replica Set | 解讀 `rs.printSecondaryReplicationInfo()` 落後秒數 | DIAG-021（replication lag 成長情境，含 `rs.printSecondaryReplicationInfo()`） | Yes | **A** | DBA-DIAG-002 | 不新增 |
| CMD-SRV-001 | Server | `db.serverStatus()` 檢查連線/記憶體/uptime | DIAG-003/DIAG-004 已測 serverStatus 連線相關欄位 | Yes | **A** | DBA-PERF-002 | 不新增 |
| CMD-SRV-002 | Server | `db.currentOp({secs_running:{$gte:30}})` 找長時間查詢 | DIAG-017 完全對應 | Yes | **A** | DBA-DIAG-001 | 不新增 |
| CMD-SRV-003 | Server | `db.killOp(opid)` 終止操作 | DIAG-018 完全對應 | Yes | **A** | DBA-DIAG-001 | 不新增 |
| CMD-SRV-004 | Server | `db.adminCommand({getParameter:'*'})` 查伺服器參數 | 無對應題目 | Yes（DBA-ADMIN-002 設定管理） | **B** | DBA-ADMIN-002 | 新增 **ADMIN-021** |
| CMD-SRV-005 | Server | 解讀 `serverStatus()` connections 欄位（餘量判斷） | DIAG-004 已測 `connections.available` 趨近於零的解讀 | Yes | **A** | DBA-PERF-002 | 不新增 |
| CMD-DIAG-001 | Diagnostics | `db.orders.stats()` 查文件數/儲存空間/索引大小 | 無對應題目（`.stats()` 指令本身完全沒被測過） | Yes | **B** | DBA-PERF-002 | 併入新題 DIAG-025 |
| CMD-DIAG-002 | Diagnostics | 解讀 `.stats()` 輸出片段（索引大小佔比） | 無對應題目 | Yes | **B** | DBA-PERF-002 | 新增 **DIAG-025** |
| CMD-DIAG-003 | Diagnostics | `rs.printReplicationInfo()` 查 oplog window | BKUP-010/BKUP-020 已從 PITR/RPO 角度深入測 oplog window 概念 | Yes | **A** | DBA-BKUP-003 | 不新增 |
| CMD-DIAG-004 | Diagnostics | `db.stats()`（整個資料庫層級）統計 | 無對應題目 | Yes | **B** | DBA-DIAG-001 | 新增 **DIAG-026** |
| CMD-DIAG-005 | Diagnostics | 解讀 `rs.status()` optimeDate 差距擴大 = 嚴重落後 | DIAG-021 情境重疊（replication lag 成長、原因分析） | Yes | **A** | DBA-DIAG-002 | 不新增 |
| CMD-USER-001 | Users & Roles | `db.createUser()` 建立唯讀使用者 | SEC-001 完全對應（"哪個指令建立新使用者"） | Yes | **A** | DBA-SEC-002 | 不新增 |
| CMD-USER-002 | Users & Roles | `db.grantRolesToUser()` 疊加角色，不重建帳號 | SEC-002/SEC-010 測角色概念，但沒測「疊加 vs 重建」這個操作判斷 | Yes | **B** | DBA-SEC-002 | 併入新題 SEC-020（與 CMD-USER-004 合併） |
| CMD-USER-003 | Users & Roles | `db.getUsers()` 稽核使用者/角色清單 | 無對應題目 | Yes | **B** | DBA-SEC-002 | 新增 **SEC-021** |
| CMD-USER-004 | Users & Roles | `db.revokeRolesFromUser()` 收回角色但保留帳號 | 無對應題目（SEC 題目沒測 revoke 操作） | Yes | **B** | DBA-SEC-002 | 新增 **SEC-020** |
| CMD-USER-005 | Users & Roles | 解讀 `db.getUsers()` 角色「各自綁定不同 db」的範圍 | SEC-010 測的是「角色疊加取最寬鬆」（同一情境不同機制），不是「角色分別作用在不同 db」 | Yes | **B** | DBA-SEC-002 | 新增 **SEC-022** |
| CMD-IDX-001 | Index & Query | `db.orders.getIndexes()` 列出現有索引 | 無對應題目，但本身是純唯讀列舉指令，判斷點很薄 | Yes（但邊際價值低） | **D** | DBA-IDX-001 | 不新增（過於瑣碎，IDX-025/026 已涵蓋鄰近的建/刪索引判斷） |
| CMD-IDX-002 | Index & Query | `db.orders.createIndex({customerId:1})` 作為慢查詢補救 | IDX-004/008/010/015-017/024/PERF-002 都是「診斷」慢查詢（explain 判讀），沒有題目測「診斷後該做什麼補救」 | Yes | **B** | DBA-PERF-001 | 新增 **IDX-025** |
| CMD-IDX-003 | Index & Query | `dropIndex(name)` vs `dropIndexes()` 差異 | 無對應題目（既有題目都在測建索引/查計畫，沒測移除索引的風險差異） | Yes | **B** | DBA-IDX-001 | 新增 **IDX-026** |
| CMD-IDX-004 | Index & Query | `explain('executionStats')` 判斷 IXSCAN vs COLLSCAN | IDX-008/010/016/017/024、PERF-002 高度重疊，是題庫覆蓋最完整的概念之一 | Yes | **A** | DBA-PERF-001 | 不新增 |
| CMD-IDX-005 | Index & Query | 解讀 `winningPlan` 為 `COLLSCAN` | IDX-008、PERF-002 完全對應 | Yes | **A** | DBA-IDX-002 | 不新增 |
| CMD-BAK-001 | Backup | `mongodump --db --out` 完整資料庫備份 | BKUP-001 完全對應（"哪個工具做邏輯備份"） | Yes | **A** | DBA-BKUP-001 | 不新增 |
| CMD-BAK-002 | Backup | `mongodump --collection=orders` 只備份單一 collection | 無題目測 `--collection` flag 本身，但 BKUP 題庫已密集測 mongodump 的其他 flag（`--oplog`/`--excludeCollection`/`--gzip`） | Yes（但屬於同一指令家族的機械變體） | **D** | DBA-BKUP-001 | 不新增（跟既有 mongodump flag 系列題目太相似，邊際價值低） |
| CMD-BAK-003 | Backup | `mongorestore --nsFrom/--nsTo` 還原到不同資料庫驗證 | BKUP-006 完全對應（"select all that apply" 測 `--nsFrom/--nsTo/--nsInclude`） | Yes | **A** | DBA-BKUP-001 | 不新增 |
| CMD-BAK-004 | Backup | `countDocuments({})` 還原後驗證文件數 | 無對應題目（既有 BKUP 題目都在測備份/還原指令本身，沒測「還原後怎麼驗證」這一步） | Yes | **B** | DBA-BKUP-001 | 新增 **BKUP-022** |
| CMD-BAK-005 | Backup | 解讀 `E11000 duplicate key` 還原錯誤 | BKUP-015 完全對應（幾乎同一個情境：沒加 `--drop` 導致 E11000） | Yes | **A** | DBA-BKUP-001 | 不新增 |

## 分類統計

| 分類 | 數量 | Scenario ID |
|---|---|---|
| A — Already Covered | 15 | REPL-003/004/005、SRV-001/002/003/005、DIAG-003/005、USER-001、IDX-004/005、BAK-001/003/005 |
| B — Missing + Certification Relevant | 13 | REPL-001/002、SRV-004、DIAG-001/002/004、USER-002/003/004/005、IDX-002/003、BAK-004 |
| C — Practical DBA Only | 0 | （無——Command Trainer 30 題在 M16A 建立時就已經是刻意挑選過的 certification-aligned 內容，不是像原始教材那樣包含 Ops Manager 特定操作，因此這裡沒有 C 類，這點本身也值得記錄） |
| D — Duplicate / Low Value | 2 | IDX-001（`getIndexes()` 純列舉，過於瑣碎）、BAK-002（`mongodump --collection` 與既有 mongodump flag 題目系列太相似） |

## 從 13 個 B 類缺口 → 10 題新增題目

依照「不機械搬、只補真正的缺口，且相近概念合併出題」的原則，13 個 B 類 scenario 被整併成
**10 題新增 Practice 題目**（詳見 [下方新增題目清單](#新增-10-題-practice-題目) 與
`docs/milestones.md`）：

| 新增題目 | 涵蓋的 Scenario | 說明 |
|---|---|---|
| REPL-022 | CMD-REPL-001 + CMD-REPL-002 | 兩者都是「用 `rs.status()` 判斷/解讀健康狀態」的同一組技能，合併成一題情境題 |
| ADMIN-021 | CMD-SRV-004 | 獨立成題 |
| DIAG-025 | CMD-DIAG-001 + CMD-DIAG-002 | Collection 層級 `.stats()` 的指令辨識與輸出解讀，合併成一題 |
| DIAG-026 | CMD-DIAG-004 | 資料庫層級 `db.stats()`，跟 collection 層級是不同範圍，獨立成題 |
| SEC-020 | CMD-USER-002 + CMD-USER-004 | grant/revoke 是同一組「修改既有使用者角色」技能的一體兩面，合併成一題（select all） |
| SEC-021 | CMD-USER-003 | 獨立成題 |
| SEC-022 | CMD-USER-005 | 獨立成題（跟 SEC-010 的「角色疊加」是不同情境，值得獨立） |
| IDX-025 | CMD-IDX-002 | 獨立成題（既有題庫只測診斷，這題補「補救動作」） |
| IDX-026 | CMD-IDX-003 | 獨立成題（`dropIndex` vs `dropIndexes` 是獨立的風險判斷） |
| BKUP-022 | CMD-BAK-004 | 獨立成題（還原後驗證，跟既有 mongorestore 指令題目角度不同） |

## 新增 10 題 Practice 題目

完整題目內容（題幹、選項、正解、explanation、source）已直接寫入對應的
`questions/*.json` 檔案，並在 `curriculum/question_objective_map.json` 補上對應的
mapping entry。所有新題都：

- 英文題幹、英文選項（`explanation`/`wrong_answer_explanations` 保留中文）
- Mapping 到既有 Domain/Topic/Objective，沒有新增任何虛構 objective
- `source_type: official_documentation`、`verification_status: VERIFIED_DOCUMENTATION`，
  `source_refs` 指向對應的 MongoDB Manual 頁面（都是穩定、有官方文件可查的標準指令，沒有一題
  用官方真題或 exam dump）
- 跟既有 200 題（含彼此之間）做過關鍵字重疊檢查，沒有發現真正的概念重複

| 新題目 ID | Domain | Topic | Objective | 概念 |
|---|---|---|---|---|
| REPL-022 | Replication | Elections & Failover | DBA-REPL-002 | 解讀 `rs.status()` 裡 `health:0` 代表無法連線 |
| ADMIN-021 | Server & Cluster Administration | Process & Configuration Management | DBA-ADMIN-002 | `db.adminCommand({getParameter:'*'})` 查伺服器參數 |
| DIAG-025 | Monitoring & Diagnostics | Monitoring | DBA-PERF-002 | 解讀 collection `.stats()` 輸出（索引大小佔比） |
| DIAG-026 | Monitoring & Diagnostics | Diagnostic Commands | DBA-DIAG-001 | `db.stats()` 資料庫層級統計 vs collection 層級 |
| SEC-020 | Security | Authorization | DBA-SEC-002 | `grantRolesToUser`/`revokeRolesFromUser` 疊加/收回角色（不重建帳號） |
| SEC-021 | Security | Authorization | DBA-SEC-002 | `db.getUsers()` 稽核使用者/角色清單 |
| SEC-022 | Security | Authorization | DBA-SEC-002 | 角色各自綁定不同資料庫（per-db scoping） |
| IDX-025 | Indexing & Query Performance | Query & Index Performance | DBA-PERF-001 | `createIndex` 作為無索引慢查詢的補救動作 |
| IDX-026 | Indexing & Query Performance | Indexing | DBA-IDX-001 | `dropIndex(name)` vs `dropIndexes()` 風險差異 |
| BKUP-022 | Backup & Restore | Logical Backup | DBA-BKUP-001 | `countDocuments({})` 還原後驗證文件數 |

## Command Trainer 現況

這次分析確認 Command Trainer 目前的 30 個 scenario 本身內容沒有問題（M16A 建立時就已經是
certification-aligned 的內容，不需要修改），只是其中 13 個涵蓋的技能在 Practice 認證題庫裡
還沒有對應題目。這個缺口已經用上述 10 題新增題目補上；Command Trainer 本身維持現狀，不刪除、
不改內容、不繼續投入新的 UI/功能開發（見 `docs/milestones.md` 的 V1.1 Practice Flow
Improvement 段落與 README 的 Command Trainer 現況說明）。
