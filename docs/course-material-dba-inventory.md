# Course Material Inventory（V1.1 Phase B）

對 `mongoDB上課/` 資料夾做的唯讀盤點（read-only，沒有修改任何原始教材檔案）。
目的：先搞清楚這批教材裡實際有什麼，再決定哪些真的跟 MongoDB Associate DBA
Certification / 實務 DBA 能力有關（分類結果見
[`course-material-dba-mapping.md`](course-material-dba-mapping.md)）。

## 0. 安全性提醒（優先看這段）

掃描過程中發現資料夾裡混了兩個看起來是真實帳密的檔案，**內容完全沒有被讀取或記錄**：

- `messageImage_1767750187778.jpg`——螢幕截圖，畫面上有一組看起來是真實的資料庫
  使用者名稱與密碼（明碼顯示）。
- `使用者帳密.docx`——檔名本身就是「使用者帳密」，直接視為憑證檔案跳過，沒有開啟。

**建議你把這兩個檔案從教材資料夾移除或加密保存**，它們跟課程內容無關，混在同一個
資料夾裡容易被誤當成教材的一部分處理（例如未來如果要把整個資料夾上傳到某個
第三方服務，這兩個檔案會一起被送出去）。

## 1. 檔案總數與可解析狀況

- 資料夾底下總檔案數（含 macOS 系統雜訊）：283
- 排除 `.DS_Store`／`__MACOSX/` 底下的 AppleDouble 殘留檔（這些不是內容，是
  macOS 壓縮/解壓縮留下的檔案系統雜訊）後，實際內容檔案：約 140 個，但其中
  大量是**同一份教材的重複副本**（見下方「重複副本說明」）。
- **實際去重後的獨立課程模組**：約 33 個 PDF/txt 教材檔（32 個課程模組 PDF +
  1 個 Atlas 申請步驟 PDF），分屬 11 個課程代碼（course code）。
- 額外的獨立檔案（非課程模組）：2 張圖片（1 張已讀取、1 張是憑證截圖跳過）、
  2 個 pptx、1 個 docx（憑證，跳過）、1 個 doc（RTF 格式，見下方無法解析清單）、
  1 個 txt（講師聯絡資訊）。

### 重複副本說明

`mongoDB上課/` 底下同一批課程（DEV400、MDB100_0107、MDB200、MDB300）**同時**
存在於：
1. 資料夾根目錄下（例如 `mongoDB上課/MDB100 - MongoDB Database and Security_0107/`）
2. `mongoDB上課/【全教材】04教育訓練教材/<課程>.zip` 解壓縮後的資料夾（例如
   `【全教材】04教育訓練教材/MDB100 - MongoDB Database and Security/...`）

這兩份內容是同一份教材的重複副本，不是不同版本。本次盤點以
`【全教材】04教育訓練教材/` 底下的版本為準（因為這裡還有根目錄沒有的課程，例如
DEV500、DA610、DA640、DS110、OA620、OA630、OFS400），根目錄的重複副本不重複列出。

## 2. 無法解析的檔案（明確列出，沒有假裝已讀）

| 檔案 | 格式 | 無法解析原因 |
|---|---|---|
| `題庫/必考.doc` | 副檔名是 `.doc`，但實際內容是 **RTF 格式**（`{\rtf1...`），內嵌了字型表與一張二進位 PNG 圖片 | 本機沒有 RTF 專用解析工具（`unrtf` 不存在），`antiword` 明確回報「不是 Word 文件，可能是 RTF」；嘗試用簡易腳本剝除 RTF 控制碼後，輸出摻雜大量字型表 metadata 與圖片二進位資料，不是可靠的純文字內容，**沒有把這個結果當作已讀取的內容使用**。如果這份檔案的內容重要（檔名「必考」暗示可能是「必考重點」清單），建議你直接在 Word/LibreOffice 打開另存成 `.txt` 或 `.pdf`，我可以再重新讀取。 |
| `使用者帳密.docx` | docx | 刻意不讀取——檔名本身就表明是帳密檔案，見上方安全性提醒 |
| `messageImage_1767750187778.jpg` | jpg | 刻意不讀取——內容是真實帳密截圖，見上方安全性提醒 |
| `OA620 - 02 - Ops Manager Sizing, Installation and Configuration.docx` | docx | 沒有另外開啟——同名同編號的 PDF（`Student Handouts/OA620 - 02 - ....pdf`）已經讀取，推測是同一份內容的 docx 版本，為避免重複沒有另外解析；如果這個推測錯誤（docx 版本內容其實不同），請告訴我，我可以另外讀取確認 |

## 3. 課程模組清單

以下每個課程代碼是 MongoDB 官方教育訓練的課程單位（course code），底下列出
每個模組（module）實際讀到的內容摘要。**判讀方式**：txt 格式的「Instructor
Handouts」內容其實是「投影片編號 + 講師現場要打的指令」腳本，不是完整教材內容；
真正的教材內容在 PDF 格式的「Student Handouts」（投影片本身），本次盤點主要
依據 PDF 內容判讀 major topics。

### MDB100 - MongoDB Database and Security（4 模組）

| 模組 | 類型 | Major Topics（實際讀到的內容） |
|---|---|---|
| 01 - Introduction to MongoDB and Atlas | PDF | Why a new Database、MongoDB Terminology、Benefits of MongoDB、When to use MongoDB、MongoDB vs RDBMS、The MongoDB Atlas Platform |
| 02 - Storage and Retrieval Part 1 | PDF | Creating Documents（insertOne）、Reading Documents、Cursors |
| 03 - Storage and Retrieval Part 2 | PDF | Range/Logic Operators（$gt 等）、Updating Documents（絕對/相對/條件式變更）、Deleting Documents |
| 04 - Security | PDF | Authentication mechanisms、Authorization、Roles、Encryption、Auditing、其他安全措施 |

### MDB200 - MongoDB Optimization and Performance（4 模組）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Indexes and Optimization Part 1 | PDF | 索引如何運作、何時該用索引、MongoDB 如何使用索引、索引類型與選項、效能與限制、壓縮 |
| 02 - Indexes and Optimization Part 2 | PDF | Multikey Indexes（陣列索引）、Array of Documents 索引、Geospatial 索引（Cartesian/Spherical）、Indexing Design Fundamentals |
| 03 - Finding Slow Operations with Logs and Metrics | PDF | Database Performance Monitoring、Database Logs、Log File Format、Database Profiler、System/DB Monitoring、Causes of Slow Operations |
| 04 - Intro to Atlas Search and Atlas Vector Search | PDF | Atlas Search 是什麼、如何設定 Atlas Search Index、Atlas Vector Search、RAG 應用情境 |

### MDB300 - MongoDB Production Readiness（5 模組）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Replication Part 1 | PDF | Replication 概念、Replica Set 組成元件、Majority 概念、選舉如何發生、Read Concerns/Preferences |
| 02 - Replication Part 2 | PDF | Majority/Quorum 深入、RAFT-based 選舉機制、Arbiter、Durability/Write Concern |
| 03 - Sharding Part 1 | PDF | Sharding 概念、水平 vs 垂直擴展、Sharded Cluster 組成元件、Shard Key、Sharding 運作原理 |
| 04 - Sharding Part 2 | PDF | Shard Key Range/Cardinality、moveRange、Sharding Strategies（含 zone 案例）、驅動程式與 Sharded Cluster 互動 |
| 05 - Basic Backup Options | PDF | 為什麼需要備份、備份計畫、備份方法、`mongodump`/`mongorestore`、檔案系統備份 |

### OFS400 - Ops Manager Admin（4 模組）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Ops Manager Intro and Agent Installation | PDF | Ops Manager 是什麼、如何存取、Cloud Manager、Organizations/Projects/Users、Automation Agents |
| 02 - Ops Manager Creating Users and Clusters | PDF | Cluster Security（啟用 SCRAM-SHA、建立使用者、啟用 TLS）、設定/部署 Replica Set、Ops Manager 裡的 Data Explorer |
| 03 - Ops Manager Performance and Metrics | PDF | Ops Manager 監控（Real-time Performance Panel、DB Metrics、Alerts、DB Logs）、Ops Manager Profiler、Performance Advisor |
| 04 - Ops Manager LDAP, Backups and Administration | PDF | 進階安全性（**LDAP 已標示 deprecated**、OIDC）、Backup and Restore（啟用備份、調整 Snapshot Schedule）、Ops Manager Administration（Alerts/Audits/Diagnostic Archives） |

### OA630 - Self-Hosted Security（1 個 Full version + 1 個精簡版）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Self-Hosted Security - Full version | PDF | Setup and Installation、Access Control、Replica Sets（安全性角度）、Encryption At Rest、Network Hardening、Auditing、Secure Configuration、Migrating to Automation |
| 02 - Self-Hosted Security（精簡版） | PDF | 內容與 Full version 重疊（沒有獨立的「Topics we cover」投影片，推測是同一份教材的縮減版） |

### OA620 - Ops Manager Sizing, Installation and Configuration（2 個檔案）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01（pptx，只有這個格式） | pptx | Ops Manager Components（Oplog Store、S3/Blockstore/Filestore、Backup Daemon）、Installation & Configuration、啟用 HTTPS/TLS、Deploy Replica Set（透過 Ops Manager）、Monitoring（Automation Agent） |
| 02 | PDF + docx（docx 未另外讀取，見上方無法解析表） | 「本課程將安裝與設定一套完整的 production-ready Ops Manager 並具備運作中的備份」——實作導向的完整部署流程 |

### DEV400 - MongoDB Developer Extension（4 模組，Developer 導向）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Advanced Storage and Retrieval | PDF | Array Queries、Array Updates、Expressive Updates、Upsert Operations、findOneAndUpdate |
| 02 - Aggregation | PDF | Basic aggregations、Aggregation stages/expressions、Join and Group stages、Database internal stats、Aggregation optimization/memory usage |
| 03 - Schema Design | PDF | BSON、Container Types（Array vs Document）、Document Design Fundamentals、Linking Models、Payload/Process Fields、Dynamic Schemas、Schema Design Patterns |
| 04 - Time Series | PDF | Time-series 是什麼、MongoDB 如何支援、設定選項、查詢方式 |

### DEV500 - Data Modeling & Schema Design（1 模組，Developer 導向）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 | PDF | Modeling for MongoDB、Database Tools、Design Patterns、Anti-Patterns |

### DA610 - Advanced Queries and Data Processing（2 個檔案，Developer 導向）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Full version | PDF | Querying in MongoDB、Aggregation Stages and Expressions（Summarization/Connection/Output/Management stages）、List Comprehension、程式產生 Query/Pipeline、`$let`、聚合管線更新 |
| 02（精簡版） | PDF | 內容與 Full version 重疊（練習題導向） |

### DA640 - Application Optimization（2 個檔案，Developer/應用效能導向）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Full version | PDF | Python 101 for coders、Workshop task、Test Harness、Indexes（應用程式效能角度）、Optimizing schemas |
| 02（精簡版） | PDF | 同一份工作坊練習的縮減版 |

### DS110 - Atlas Search and Vector Search（4 模組，Search/AI 專項導向）

| 模組 | 類型 | Major Topics |
|---|---|---|
| 01 - Introduction to MongoDB and Atlas | PDF | 與 MDB100-01 內容重疊（同一份「Why MongoDB」介紹投影片） |
| 02 - Atlas Search | PDF | 存取 Atlas Search、Atlas Search Indexes、Search operators、組合 operators、Autocomplete/Highlighting/Synonyms、效能與規模 |
| 03 - Atlas Vector Search | PDF | 現代 AI 概念、向量與搜尋、Atlas Vector Search、使用案例（語意搜尋、RAG） |
| 04 - Atlas Hybrid Search | PDF | Hybrid Search、組合查詢、融合演算法（Relative Score、Reciprocal Rank） |

### 其他獨立檔案

| 檔案 | 類型 | 內容摘要 |
|---|---|---|
| `MongoDB Training_webcomm教育訓練.pptx` | pptx，181 張投影片 | **公司內部自製的 MongoDB DBA 訓練整理教材**（繁體中文），實際涵蓋：CRUD 基本操作、Schema（正規化 vs 反正規化）、索引（B-Tree、Compound Index、**ESR 原則**——Equality/Sort/Range、Blocking Sort）、Replication（Primary/Secondary、Oplog、選舉機制、Read/Write Concerns、Priority/Hidden 成員）、Sharding（Shard Key、Config Server、Key Range、Jumbo Chunk、資料平衡）、Ops Manager/Automation Agent（安裝設定、版本升級、Metrics 收集）。**這是這批教材裡對 DBA 認證最直接有價值的單一檔案**——見下方 mapping 文件的詳細說明。作者是內部一位解決方案架構師（原始檔案內含姓名，這裡不重複列出個人資訊）。 |
| `DBA考試範圍.jpg` | jpg，已讀取 | 一張 Google Drive 資料夾列表的手機截圖，上面有手繪紅圈標註 **MDB100/MDB200/MDB300/OFS400 為核心**，並有紅框寫著「**DV400作為輔助**」（DEV400 作為輔助教材）。**這是使用者/機構自己的標註，不是 MongoDB 官方文件**，但作為「這批教材裡哪些被認為是 DBA 核心」的第一手參考很有價值，本次分類結果與這個標註大致吻合 |
| `申請 MongoDB Atlas 雲端服務相關步驟.pdf` | PDF，已讀取 | 純操作性質的「如何免費申請 MongoDB Atlas + 安裝 mongosh/Compass」步驟指南，沒有概念性/考試相關內容 |
| `monog講師.txt` | txt，已讀取 | 一行文字，講師聯絡資訊（姓名與 email） |

## 4. 下一步

分類結果（哪些是 A/B/C/D）、對應到現有 31 個 objective、以及來源標註建議，見
[`course-material-dba-mapping.md`](course-material-dba-mapping.md)；題庫擴充
建議見 [`question-bank-expansion-plan.md`](question-bank-expansion-plan.md)。
