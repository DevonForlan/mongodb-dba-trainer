# V1 Release Summary — MongoDB DBA Certification Trainer

這份文件是 V1（M0–M19，含 M17.5）的正式收尾總結，給未來回顧這個專案、或決定
要不要繼續 V2（M20+）的人看。逐項細節見 [`docs/milestones.md`](milestones.md)；
這裡只整理「V1 到底做出了什麼、驗證到什麼程度、還缺什麼」。

## 1. V1 功能總覽

**題庫與考試準備**（M1-M9, M15）
- 165 題題庫，10 個 Domain、30 個 Topic，31 個官方 objective 100% coverage
- Quiz 練習 / 錯題本 / Weakness 弱點分析 / 每日複習 / Mock Exam / Progress
  Dashboard
- AI Tutor（作答後可持續追問，需自備 API key）
- Certification Readiness：內部學習指標（`Insufficient Evidence`/
  `Not Ready`/`Developing`/`Nearly Ready`/`Ready`），明確標示不是官方分數

**動手做（M16-M18）**
- Command Trainer：30 題情境式 MongoDB 指令練習，跟題庫完全分開
- 4 個 Practical Lab（對著本機 Docker MongoDB）：Replica Set Operations、
  Backup & Restore、Security & Access Control、Query Performance
- 4 個 Incident Simulator（開放式故障情境，不是選擇題）：Replica Set Member
  Down、Replication Lag、Application Connection Failure（Auth/Authz）、
  Slow Query / Missing Index，附 Practical DBA Evaluation 與 Post-Incident
  Review

**整合（M19）**
- Unified Practical DBA Readiness：整合題庫、Command Trainer、Labs、
  Incident、Mistake Book 八個維度成一個指標
- Unified Dashboard：一個頁面看到全部學習狀態
- Personalized Next Action Engine：每次建議都附「為什麼」
- Practical DBA Report 頁面：完整維度分解 + 建議訓練計畫

## 2. 架構

- **後端**：FastAPI，純函式 service 層 + 薄 router 層，`app/services/*.py`
  互相 import 重用（例如 M19 的 `practical_readiness.py` 直接呼叫
  `readiness.py`/`command_trainer.py`/`lab_engine.py` 的既有函式，不重算）
- **資料庫**：SQLite（標準庫 `sqlite3`，無 ORM），`database/schema.sql` 是
  唯一的 schema 來源，`app/db/migrations/` 底下每個 milestone 一個
  idempotent migration 腳本
- **前端**：純 HTML/CSS/JS，`app/static/js/shell.js`（App Shell）+
  `app/static/js/ui.js`（共用元件）+ 各頁面自己的 `*.js`，無框架、無建置流程
- **Docker Lab 環境**：兩個完全獨立的 compose project——
  `docker/replica-set/`（M16C/M17A/M17C/多數 Incident 共用的 3-node
  replica set）與 `docker/security-lab/`（M17B/Incident 03 專用、獨立
  `--auth` 環境），詳見 [`docs/practical-labs.md`](practical-labs.md)
- **Incident Engine**：刻意重用 Lab Framework 的執行/驗證原語（見
  [`docs/incident-simulator.md`](incident-simulator.md)），不是第二套架構
- **開發輔助**：`scripts/dev_server.py`——PID-scoped 的測試 server 啟停工具，
  避免用會誤傷本機其他 Python 程式的廣域關閉指令

詳細技術選型理由見 [`docs/architecture.md`](architecture.md)。

## 3. Milestone 總覽

| Milestone | 內容 | 狀態 |
|---|---|---|
| M0-M8 | 資料層、題庫 API、Quiz、錯題本、Weakness、每日複習、Mock Exam、Dashboard | ✅ |
| M9-M13 | 官方 Objective 對應、題庫擴充、變體題目、AI Tutor | ✅ |
| M14/M14.5 | Web UI 全面重做 | ✅ |
| M15 | Certification Readiness | ✅ |
| M16 | Command Trainer + Lab Framework + Docker Replica Set Lab | ✅ |
| M17 | Backup/Restore + Security + Performance Lab | ✅ |
| M17.5 | Live Docker Lab Validation（發現並修復 2 個真實 bug） | ✅ |
| Safety Hardening | Dev server PID-scoped 啟停 | ✅ |
| M18 | Incident Simulator（4 個情境）+ Closeout | ✅ |
| M19 | Unified Practical DBA Readiness + Dashboard 整合 | ✅ |

完整內容見 [`docs/milestones.md`](milestones.md)。

## 4. 測試現況

- **283 個 pytest 測試全部通過，0 個跳過**（本機 Docker daemon 可用時的
  最終狀態；沒有 Docker 時，Docker 相關的 live round-trip 測試會自動
  `skip`，不影響其他測試）
- M16-M19 新增的每一項功能都有：純函式邏輯測試（不需要 Docker）+ 對真的
  Docker 完整跑過一次端對端驗證（M17.5、M18 Closeout、M19 都各自做過）
- 一個端到端整合測試（`test_learning_loop_integration.py`）驗證
  Dashboard→建議→動手做→結果回饋→重新計算 這個閉環真的成立，不是個別
  系統各自測試就假設整合沒問題

## 5. Docker 驗證現況

M16C/M17A/M17C（3-node replica set）、M17B（獨立 `--auth` Security 環境）、
M18 的 4 個 Incident，全部在真的 Docker daemon 上跑過完整端對端驗證（見
`docs/milestones.md` 的 M17.5、M18 Closeout、M19 條目），包含正解路徑與至少
一個錯誤/risky 路徑。Live 驗證過程中發現並修復了 3 個只有對著真實 Docker
才會出現的 bug（`is_docker_available()` timeout 太短、`get_status()`/
`get_config()` 解析多 member 輸出的邏輯錯誤、`{target_host}` 代入誤把
執行目標當成 js 內容目標），全部已修復並補上 regression 測試。

## 6. 資料庫 Schema

完整定義見 [`database/schema.sql`](../database/schema.sql)，設計理由見
[`docs/data-model.md`](data-model.md)。V1 結束時的資料表：

| 資料表 | 用途 | 何時新增 |
|---|---|---|
| `topics`/`questions` | 認證題庫 | M1 |
| `quiz_sessions`/`quiz_session_answers` | Quiz/Mock Exam 作答紀錄 | M3 |
| `mistake_book` | 錯題追蹤 | M4 |
| `tutor_conversations`/`tutor_messages` | AI Tutor 對話紀錄 | M13 |
| `command_trainer_attempts` | Command Trainer 作答紀錄 | M16 |
| `lab_progress` | Practical Lab 完成狀態 | M16 |
| `incident_attempts` | Incident 嘗試歷程 + 評分 | M18 |

M19 的 Practical DBA Readiness **沒有新增任何資料表**——全部是 runtime 從
上面既有的表即時計算。

## 7. 已知限制

- Practical DBA Readiness 的維度權重（Certification Knowledge 25%、其餘
  6 項各 12.5%）是設計時的合理預設，不是從真實使用者資料校準出來的
- Docker Lab/Incident 的長期穩定性（大量重跑、極端 race condition、長時間
  多環境並存）未經壓力測試——已驗證的是「正確的端對端流程能跑通」，不是
  「跑一千次都不會有任何異常」
- Certification Readiness 的官方及格分數/Domain 配分比重調查結論是
  `NOT_VERIFIED_BY_US`/`NOT_OFFICIALLY_SPECIFIED`（見
  [`docs/certification-readiness-evidence.md`](certification-readiness-evidence.md)）——
  MongoDB 沒有公開這些數字，所有分數/等級都是這個工具自己的內部指標
- AI Tutor 需要使用者自備 Anthropic API key，沒有設定的話功能會誠實顯示
  「暫時無法使用」，不影響其他功能
- 這是單人本機工具，沒有多人帳號、沒有雲端部署、沒有正式 production
  等級的錯誤處理/監控——這是刻意的範圍決定，不是遺漏

## 8. M20+ 可能方向（未規劃，僅供參考）

以下都還沒有規劃細節，V1 完成不代表要做這些，只是記錄下來，未來如果要繼續
可以從這裡開始討論範圍：

- Incident Simulator 擴充更多情境（例如：磁碟空間不足、oplog 視窗過小、
  索引膨脹、connection pool 耗盡）
- Practical DBA Readiness 權重可調整化（讓使用者依自己在意的面向調整權重）
- 更長時間的 Docker Lab 穩定性/壓力測試
- 題庫持續擴充、更多官方 objective 的深度覆蓋
- 匯出/分享學習報告（例如 PDF）

**這些都需要另外討論範圍，不是 V1 的一部分，也不應該預設延續現有順序。**
