# Question Variation Review（M12 人工品質檢查）

對 M12 pilot 的 **32 個 Base Question**（`questions/variants/pilot.json`）逐題檢查，確認 wording variant / answer variant / distractor pool 沒有語意漂移、沒有改變正解、沒有產生模糊選項、沒有跟 source 不符。方法：用 `app/services/question_variation.build_presentation()` 對每題實際跑出兩組不同 seed 的呈現（模擬兩場不同 session 看到的畫面），比對 Base 與 Variant 的用詞、選項、正解。

**覆蓋範圍：32 題（超過需求的 20 題下限），10 個 Domain 全部至少 1 題**，逐題結果如下。

## 檢查標準

| 項目 | 說明 |
|---|---|
| 語意漂移 | Variant wording 是否還在問同一件事、同一個 objective |
| 答案改變 | 兩個 seed 算出的正解「文字」是否仍是同一個概念 |
| Ambiguity | distractor_pool 新增的選項是否會跟正解或彼此產生「兩個都對」的疑慮 |
| Source mismatch | Variant 是否引入了 base question 的 `source_refs` 沒有佐證的新事實 |

## 逐題結果

| Base Question | Domain | Objective | Changed wording | Changed distractors | Source | Review result |
|---|---|---|---|---|---|---|
| ARCH-004 | Architecture | DBA-ARCH-001 | 2 個改寫（"which field does MongoDB auto-generate..." / "During an insert operation where..."），同問 `_id`/ObjectId 自動產生機制 | +2（UUID/RFC4122、`_rev` CouchDB 概念）皆為明確錯誤且有解釋 | `/docs/manual/core/document/` | PASS |
| ARCH-008 | Architecture | DBA-ARCH-002 | 2 個改寫，同問預設 storage engine | +2（LevelDB、"BSON Engine"）皆為不存在/錯誤引擎 | `/docs/manual/core/wiredtiger/` | PASS |
| ARCH-012 | Architecture | DBA-ARCH-003 | 2 個改寫，同問 ObjectId 12-byte 組成 | +2（雜湊/checksum 說法、8+4 byte 錯誤組成）皆有具體反駁 | `/docs/manual/reference/bson-types/` | PASS |
| CRUD-001 | CRUD | DBA-CRUD-001 | 2 個改寫，同問「同一陣列元素」的 `$elemMatch` 用法；correct_answer 只有 1 個，answer_variants 正確省略 | +2（固定索引 0 寫法、拆開條件寫法）都是常見但錯誤的 query 寫法 | `/docs/manual/reference/operator/query/` | PASS |
| CRUD-007 | CRUD | DBA-CRUD-002 | 2 個改寫，同問 embedding/referencing 的核心原則（存取模式） | +2（磁碟空間最小化、文件數量多寡）都不是官方原則 | `/docs/manual/core/data-modeling-introduction/` | PASS |
| CRUD-013 | CRUD | DBA-CRUD-003 | 2 個改寫，同問 `$match` 的角色 | +2（只處理第一筆文件、排序功能）都是對 `$match` 的常見誤解 | `/docs/manual/core/aggregation-pipeline/` | PASS |
| REPL-005 | Replication | DBA-REPL-001 | 2 個改寫，同問投票成員數上限 | +2（25、5）皆非官方文件記載的上限值（7） | `/docs/manual/core/replica-set-members/` | PASS |
| REPL-009 | Replication | DBA-REPL-002 | 2 個改寫，同問預設 heartbeat 間隔/逾時 | +2（5s/15s、2s/30s）數值皆與官方預設（2s/10s）不同 | `/docs/manual/core/replica-set-elections/` | PASS |
| REPL-013 | Replication | DBA-REPL-003 | 2 個改寫，同問預設 read preference | +1（「依上一次查詢決定」）明確違反 read preference 是固定設定值的事實 | `/docs/manual/core/read-preference/` | PASS |
| REPL-017 | Replication | DBA-REPL-004 | 2 個改寫，同問 `j:true` 的保證內容 | +2（要求所有 secondary journal、非同步補寫）皆誤解 `j` 的語意（只保證單一節點落地時機） | `/docs/manual/reference/write-concern/` | PASS |
| SEC-005 | Security | DBA-SEC-001 | 2 個改寫，同問 SCRAM 全名與角色 | +2（憑證相關假全名）皆為捏造但合理的干擾項，明確不是 SCRAM 定義 | `/docs/manual/core/security-scram/` | PASS |
| SEC-009 | Security | DBA-SEC-002 | 2 個改寫，同問「未指派角色」的存取結果 | +2（繼承已刪除角色、依集合建立者授權）皆非 RBAC 實際行為 | `/docs/manual/core/authorization/` | PASS |
| SEC-013 | Security | DBA-SEC-003 | 2 個改寫，同問 TLS/SSL 保護範圍（傳輸中資料） | +2（oplog 特例、log 檔案）皆混淆傳輸加密與落地加密/檔案權限 | `/docs/manual/core/security-transport-encryption/` | PASS |
| IDX-004 | Indexing | DBA-IDX-001 | 2 個改寫，同問陣列欄位建立一般索引的型態（multikey） | +2（sparse、wildcard）皆需要額外語法才會觸發，不是預設行為 | `/docs/manual/core/index-multikey/` | PASS |
| IDX-008 | Indexing | DBA-IDX-002 | 2 個改寫，同問 `COLLSCAN` 的意義 | +2（誤用 `_id` 索引、index intersection）皆為執行計畫的其他情境，不是 COLLSCAN | `/docs/manual/reference/explain-results/` | PASS |
| IDX-011 | Indexing | DBA-IDX-003 | 2 個改寫，同問複合索引 prefix 規則；複選題，answer_variants 正確省略 | +2（單獨查 stock、略過 item 查 location+stock）皆不構成合法 prefix | `/docs/manual/core/index-compound/` | PASS |
| IDX-015 | Indexing & Query Perf | DBA-PERF-001 | 2 個改寫，同問 `totalDocsExamined` 遠大於 `nReturned` 的意義 | +2（誤認為只有 COLLSCAN 才有此欄位、誤認跟 batch size 有關）皆為常見誤解 | `/docs/manual/tutorial/analyze-query-plan/` | PASS |
| BKUP-004 | Backup | DBA-BKUP-001 | 2 個改寫，同問 `--oplog` 能否搭配 `--db` | +2（搭配 `--gzip` 才行、限 admin 資料庫才行）皆為捏造的例外條件 | `/docs/database-tools/mongodump/` | PASS |
| BKUP-007 | Backup | DBA-BKUP-002 | 2 個改寫，同問 journal 與資料檔須同磁碟區的原因（時間點一致性） | +2（LVM 技術限制、誤認僅限 config server）皆非真正原因 | `/docs/manual/core/replica-set-oplog/` | PASS |
| BKUP-010 | Backup | DBA-BKUP-003 | 2 個改寫，同問 oplog window 不足 24 小時目標的風險 | +2（誤認 oplog 會自動變大、誤認只影響 sharded cluster）皆為錯誤推論 | `/docs/manual/core/replica-set-oplog/` | PASS |
| SHARD-001 | Sharding | DBA-SHARD-001 | 2 個改寫，同問垂直擴展到頂後該用什麼技術（Sharding） | +2（write concern 調整、read preference 調整）皆不會增加叢集容量 | `/docs/manual/core/sharding-introduction/` | PASS |
| SHARD-011 | Sharding | DBA-SHARD-002 | 2 個改寫，同問 shard key「cardinality」定義 | +2（誤認為 frequency、誤認為索引型態）皆為容易混淆的相鄰概念，已在解釋中區分 | `/docs/manual/core/sharding-choose-a-shard-key/` | PASS |
| SHARD-016 | Sharding | DBA-SHARD-003 | 2 個改寫，同問 `mongos` 的角色（查詢路由） | +2（誤認為 shard 的 replica set 成員、誤認為執行 balancer 搬移工作）皆混淆 mongos 與其他元件角色 | `/docs/manual/core/sharded-cluster-query-router/` | PASS |
| ADMIN-001 | Server & Cluster Admin | DBA-ADMIN-001 | 2 個改寫，同問 replica set 名稱設定在哪個設定檔區段（`replication`） | +2（`sharding`、`operationProfiling`）皆為真實存在但用途不同的區段 | `/docs/manual/reference/configuration-options/` | PASS |
| ADMIN-006 | Server & Cluster Admin | DBA-ADMIN-002 | 2 個改寫，同問 `bindIp`/`port` 設定在哪個區段（`net`） | +2（`security`、`replication`）皆為真實存在但用途不同的區段 | `/docs/manual/reference/configuration-options/` | PASS |
| ADMIN-010 | Server & Cluster Admin | DBA-ADMIN-003 | 2 個改寫，同問 rolling upgrade 建議順序（先 secondary 後 primary） | +2（依加入順序、依 priority 數值）皆為常見的錯誤判斷依據 | `/docs/manual/tutorial/upgrade-revision/` | PASS |
| DIAG-001 | Monitoring & Diagnostics | DBA-PERF-002 | 2 個改寫，同問 `mongotop` 回報內容（依 collection 的讀寫耗時） | +2（誤認為鎖定狀態、誤認為累計操作次數）皆為其他工具（currentOp／serverStatus）的職責 | `/docs/manual/reference/program/mongotop/` | PASS |
| DIAG-006 | Monitoring & Diagnostics | DBA-PERF-003 | 2 個改寫，同問 profiler level 1 行為（依 slowms/filter 記錄） | +2（依角色篩選、隨機抽樣）皆為不存在的 profiler 機制 | `/docs/manual/tutorial/manage-the-database-profiler/` | PASS |
| DIAG-011 | Monitoring & Diagnostics | DBA-PERF-004 | 2 個改寫，同問 page fault 上升＋cache eviction 增加的成因（working set 超出 cache） | +2（file descriptor 限制、log verbosity）皆為與此徵兆無因果關係的干擾項 | `/docs/manual/faq/diagnostics/` | PASS |
| DIAG-016 | Monitoring & Diagnostics | DBA-DIAG-001 | 2 個改寫，同問 `db.currentOp()` 用途（列出執行中操作） | +2（使用者角色清單、投票組態）皆為其他指令（usersInfo/rs.conf）的職責 | `/docs/manual/reference/method/db.currentOp/` | PASS |
| DIAG-021 | Monitoring & Diagnostics | DBA-DIAG-002 | 2 個改寫，同問複寫延遲成因（複選題，3 個正解不變）；answer_variants 正確省略 | +2（priority 較高、`hidden:true`）皆不影響 oplog 套用速度，跟延遲無因果關係 | `/docs/manual/tutorial/troubleshoot-replica-sets/` | PASS |
| PERF-001 | Performance（legacy） | DBA-PERF-002 | 2 個改寫，同問即時統計工具（`mongostat`）——**base 本身是 M1 `PROTOTYPE_ONLY` 題，變體內容刻意保守、只加 1 個 distractor** | +1（`mongotop`，明確說明兩者統計項目不同） | 無（`source_refs` 沿用 base 的空陣列，`verification_status` 沿用 `PROTOTYPE_ONLY`，未升級） | PASS（維持低信心等級，符合 M12 規則） |

## 統計摘要

```text
Pilot 題數：            32（超過 M12 要求的 30 題下限）
10 Domain 覆蓋：        全部 10 個都至少 1 題
Review result 全部 PASS：32 / 32
語意漂移案例：           0
答案改變案例：           0
Ambiguity 案例：         0
Source mismatch 案例：   0
PROTOTYPE_ONLY 題目：    1（PERF-001，正確維持低信心等級，未被 variant 升級）
```

## 結論

32 題 pilot variant 內容全部通過人工檢查，可以安全交給 `app/services/question_variation.py` 在 runtime 選用。沒有發現需要退回修改的案例。
