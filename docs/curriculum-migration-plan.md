# Curriculum Migration Plan（M9 規劃 → **EXECUTED IN M10**）

> **狀態：EXECUTED IN M10。** 下面整份文件保留原始 M9 規劃內容（歷史決策紀錄，決策理由不重寫），
> 實際執行結果、跟原計畫的差異，見文件最後的「M10 執行結果」一節。

這份文件只提出「`curriculum/topics.json` 該怎麼改」的規劃。**M9 不執行任何大規模 migration**，因為 `questions/*.json`、`quiz_session_answers`、`mistake_book`、Weakness、Dashboard、Mock Exam 都已經在引用現有的 6 個 topic，貿然重排 `topic_id` 會讓這些既有資料的關聯全部錯亂。

## 現況（migration 前）

`curriculum/topics.json`：6 個 topic，`category`（Domain）跟 `name`（Topic）目前是 1:1 對應：

```
ARCH-1   Architecture      → Architecture Fundamentals
REPL-1   Replication       → Replication
SEC-1    Security          → Security
IDX-1    Indexing          → Indexing
BKUP-1   Backup            → Backup & Restore
PERF-1   Performance       → Performance
```

## 1. 哪些 Domain 保留

全部 6 個**原封不動保留**，`code`、`id` 都不變：Architecture、Replication、Security、Indexing、Backup、Performance。這次調查沒有找到任何證據顯示這 6 個分類本身是錯的，只有「不夠完整」的問題。

## 2. 哪些 Domain 新增

新增 **3 個** Domain（把 [`certification-objective-map.md`](certification-objective-map.md) 原本列的 4 個候選新 Domain 裡的 Monitoring & Diagnostics／Diagnostics & Debugging 合併成 1 個，理由見下方第 3 點）：

| 新 Domain | 建議 `code` | 對應 objective |
|---|---|---|
| CRUD Operations & Data Modeling | `CRUD-1` | DBA-CRUD-001~003 |
| Sharding | `SHARD-1` | DBA-SHARD-001~003 |
| Server & Cluster Administration | `ADMIN-1` | DBA-ADMIN-001~003 |
| Monitoring & Diagnostics（合併後） | `DIAG-1` | DBA-PERF-002/003/004 + DBA-DIAG-001/002 |

這些全部用**新的 `topic_code`**，用 `INSERT`（新增列）方式加進 `curriculum/topics.json`，**不動任何現有的 `code`**。

## 3. 哪些 Topic 拆分／合併

### 建議合併：「Monitoring & Diagnostics」+「Diagnostics & Debugging」→ 一個 Domain

`certification-objective-map.md` 原本把這兩個列成獨立候選 Domain，因為調查當下無法確定官方是否真的分兩塊。**這份 migration plan 做出明確決定**：先合併成一個 Domain（`DIAG-1`），因為：
- 官方 professional-certification 頁面只提到一個籠統的 "monitoring"，2019 課程對應只提到一個 "Diagnostics & Debugging"（M312），沒有證據顯示官方把這兩者當成兩個分開的大分類
- 分成兩個 Domain 但底下 objective 各只有 2-3 個，會讓 curriculum 過度碎片化，不符合 V1「避免過度複雜」的原則
- 如果之後拿到真的 Study Guide 內容證實這兩者其實不同，**再從這個合併版本拆回去比從一開始就拆錯再合併容易**（拆分只需要新增 topic + 改 `topic_id` 指向，合併需要處理 ID 衝突）

### 建議評估但暫不執行：「Performance」是否該拆成「Query Performance」+「Monitoring」

現有的 `PERF-1 Performance` topic 目前同時裝了：mongostat（監控）、explain()/COLLSCAN（查詢效能）、效能問題成因（診斷）。研究發現 `DBA-PERF-001`（官方引用編號 "3.1"，跟 index performance 有關）在語意上更接近 Indexing domain，而不是一般的「效能監控」。

**兩個可能方案，這裡不擅自選一個執行**：

- **方案 A（保守）**：`Performance` topic 維持現狀不拆，新的 `DIAG-1 Monitoring & Diagnostics` domain 只承接目前完全沒有題目對應的監控/診斷 objective（`DBA-PERF-002/003/004`、`DBA-DIAG-001/002`），`DBA-PERF-001` 留在 Indexing 底下。**這是本計畫預設建議**，改動最小。
- **方案 B（跟官方編號對齊）**：把 `PERF-002`（COLLSCAN 題）從 `Performance` topic 移到 `Indexing` topic 底下（因為它本質是 explain() 輸出判讀），`Performance` topic 改名聚焦在監控/診斷。

**建議採用方案 A**，等 M10 實際拿到官方 Study Guide 內容驗證 `DBA-PERF-001` 的真正定位後，再決定是否執行方案 B。方案 B 需要修改一題既有題目的 `topic_code`（`PERF-002`），屬於會動到既有題目分類的異動，應該要有更高的把握才做。

## 4. 現有 question 如何 migration

**不需要 migration**。這次規劃**沒有要求修改任何現有題目的 `topic_code`**（方案 A 前提下）。新增的 3-4 個 Domain 目前完全沒有題目，之後 M11 出新題時直接用新的 `topic_code`（例如 `CRUD-1`、`SHARD-1`）就好，不影響 `questions/*.json` 裡現有的 20 題。

如果之後決定執行方案 B（搬動 `PERF-002`），做法是：
1. 修改 `questions/performance.json` 裡 `PERF-002` 的 `topic_code` 欄位，從 `PERF-1` 改成 `IDX-1`
2. 重新執行 `python -m app.db.seed`（原本就是 upsert，會用 `question_code` 找到既有的 `PERF-002` 這一列並更新它的 `topic_id`）
3. **注意**：這樣做之後，`PERF-002` 過去所有的作答紀錄（`quiz_session_answers`）、錯題本紀錄（`mistake_book`）都還是連到同一個 `question_id`（因為 `question_id` 是資料庫內部的 auto-increment，不會因為 `topic_id` 改變而變），所以歷史作答紀錄不會遺失，但**過去計算出來的 Weakness / Dashboard 統計會反映在新的 topic 分類下**，使用者看到的「Performance 正確率」跟「Indexing 正確率」數字會跟遷移前不一樣（因為分母/分子的題目歸屬變了）。這件事應該在執行前先告知使用者。

## 5. 現有 trainer.db 如何保持相容

**完全相容，不需要特別處理**。原因：

- 新增 Domain/Topic 是對 `topics` 表**新增列**，不修改、不刪除既有的 6 列
- `app/db/seed.py` 的 `seed_topics()` / `seed_questions()` 都是用 `ON CONFLICT DO UPDATE`（upsert），重新執行對現有資料是安全的，不會產生重複
- 現有的 `quiz_sessions`、`quiz_session_answers`、`mistake_book` 全部用 `question_id`／`topic_id`（資料庫內部的 `INTEGER PRIMARY KEY`）當外鍵，不是用 `code` 字串，所以新增列完全不影響既有列的外鍵關聯
- Weakness（`app/routers/stats.py`）、Dashboard（`app/routers/dashboard.py`）、Mock Exam 都是即時查詢現有資料表算出來的，新增的 Domain 在還沒有題目、還沒有作答紀錄之前，自然會顯示成「Not Enough Data」，不會讓既有畫面出錯或需要改程式碼

## 6. 是否需要 schema migration

**M9/新增 Domain 階段：不需要**。目前 `database/schema.sql` 的 `topics`／`questions` 表結構已經足夠承載新的 Domain/Topic/題目，`category` 欄位本來就是自由文字，不是寫死的列舉。

**未來（M11/M12 階段）可能需要考慮**：如果之後想在資料庫層面正式追蹤「這一題對應哪個 official objective」（例如讓 `/api/stats/topics` 之類的 API 也能用 `objective_id` 查詢覆蓋率，而不是只能在 markdown/JSON 文件裡人工比對），屆時會需要在 `questions` 表新增一個可為 NULL 的 `objective_id TEXT` 欄位（沿用 M6/M7 用過的「`ALTER TABLE ADD COLUMN`」最小異動模式，不需要新建關聯表，因為目前規則是「一題對應一個 objective」，不是多對多）。**這是 M11/M12 的規劃範圍，M9 現在不需要做這個 schema 異動**。

## 7. 執行順序建議（給 M10 參考，M9 不執行）

1. 先確認方案 A vs B（Performance 拆分）——建議直接採 A，除非拿到官方 Study Guide 逐字內容佐證 B
2. 在 `curriculum/topics.json` 新增 3 個新 Domain 的 topic 定義（`CRUD-1`、`SHARD-1`、`ADMIN-1`、`DIAG-1`，共 4 個新 topic_code）
3. 執行 `python -m app.db.seed`，確認新 topic 正確寫入 `trainer.db` 且既有 6 個 topic 沒有被覆蓋掉不該變的欄位
4. 用 `/api/topics`、`/api/domains` 確認新 Domain 出現在既有 API 回應裡，且既有 6 個 Domain 的 `question_count` 沒有變動
5. 這時候題庫仍然是 0 題對應新 Domain，屬於預期狀態，等 M11 再出題

---

## M10 執行結果

方案 A（Performance 不拆分）如期採用。實際執行跟本規劃有兩個重要差異，記錄如下：

### 差異一：新 Domain 底下不是只有 1 個 topic_code，而是照 `certification_objectives.json` 的粒度拆細

M10 的需求明確要求「每一個 Domain 不能只是一個大型 Topic」（以 Replication 為例，要求拆成 Replica Set Architecture / Elections & Failover / Read-Write Semantics 等）。這比本規劃原本設想的「4 個新 Domain 各只用 1 個 topic_code（`CRUD-1`/`SHARD-1`/`ADMIN-1`/`DIAG-1`）」更細，所以實際執行時：

- 4 個新 Domain 底下，直接照 `certification_objectives.json` 的 `(domain, topic)` 組合各自建立對應的 topic（CRUD 3 個、Sharding 3 個、Server & Cluster Administration 3 個、Monitoring & Diagnostics 5 個，共 14 個新 topic）
- **既有 6 個 Domain 也同樣被拆細**：`Replication`（+3：Replica Set Architecture / Elections & Failover / Read-Write Semantics）、`Security`（+3：Authentication / Authorization / Encryption）、`Backup`（+3：Logical / Physical / Point-in-Time Recovery）、`Indexing`（+1：Query & Index Performance，對應唯一另一個 `exam_objective` 缺口 `DBA-PERF-001`）。`Architecture` 跟原本的 `IDX-1`（Indexing 主 topic）因為本來就跟 `certification_objectives.json` 的 topic 粒度 1:1，沒有新增。
- **既有 6 個 topic_code（`ARCH-1`/`REPL-1`/`SEC-1`/`IDX-1`/`BKUP-1`/`PERF-1`）完全沒有被 rename、delete、或搬動題目**——新的細分 topic 都是「新增」的空 topic（0 題），舊 topic 連同它們現有的題目、作答紀錄原封不動保留，兩者在同一個 Domain（`category`）底下並存。這是刻意的設計：舊 topic 代表「歷史上已有的題目實際落在哪裡」，新 topic 代表「未來 M11 出題時，官方分類上應該落在哪裡」。細節與理由見 [`data-model.md`](data-model.md)。

最終：**6 → 10 個 Domain，6 → 30 個 Topic**（6 個舊 topic 保留 + 24 個新 topic）。

### 差異二：Stable ID 命名沒有用 `CRUD-1`/`SHARD-1` 這種代號，改用可讀的 kebab-case slug

因為新 topic 數量比原規劃多，繼續用 `SHARD-1`/`SHARD-2` 這種代號可讀性不夠，改採 `sharding-fundamentals`、`replication-elections` 這類語意化的 kebab-case `topic_id`，跟舊 topic 的 `ARCH-1` 風格刻意做出區隔（一眼就能看出是舊 topic 還是 M10 新增的細分 topic）。`domain_id`（例如 `replication`、`sharding`）是新增的 JSON-only 欄位，只存在於 `curriculum/topics.json`，不寫進 SQLite（原因見下方「差異三」）。

### 差異三：完全沒有做 schema migration（比本規劃第 6 節「未來可能需要」更保守）

本規劃原本說「如果要在資料庫層面追蹤 objective_id，未來可能要幫 `questions` 表加欄位」。M10 判斷：Coverage 計算（`app/services/curriculum.py` 的 `compute_domain_coverage()`）只需要 `curriculum/question_objective_map.json`（M9 已經有 question_code → objective_id 的對應）跟 `certification_objectives.json` 兩份 JSON 就能算，完全不需要 SQL 查詢。因此 **M10 沒有對 `database/schema.sql` 做任何修改**，`topics`/`questions` 表結構跟 M0-M8 完全一樣，`objective_id`/`domain_id` 等 certification metadata 只存在 `curriculum/topics.json`。真實 `database/trainer.db` 的異動只有：先備份（`database/trainer.db.bak-<timestamp>`），再重新執行 `python -m app.db.seed`（純 upsert，既有 20 題與既有作答紀錄／錯題本完全未受影響，`topics` 表從 6 列變成 30 列）。
