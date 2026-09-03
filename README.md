# MongoDB DBA Certification Trainer

個人使用的 **MongoDB Associate Database Administrator Certification** 準備工具，目標是同時準備考試、建立實際 DBA 能力。

> 目前狀態：**M1–M8（V1）全部完成**（題庫、Quiz 練習、作答計分、錯題紀錄、Weakness 弱點分析、每日複習、Mock Exam、Progress Dashboard 都可運作）。V1 之後接續 **M9 Official Objective Mapping**、**M10 Curriculum Expansion**、**M11 Question Bank Expansion**、**M12 Question Variation & Randomization**、**M13 AI Tutor**、**M14/M14.5 Web UI Redesign**、**M15 Certification Readiness**（皆已完成）：`curriculum/topics.json` 是 10 個 Domain、30 個 Topic 的 Domain→Topic→Objective 結構，題庫 **165 題**，31 個官方 objective **Objective Coverage 100%**；所有模式（Practice/Weak Review/Daily Review/Mock Exam）的選項都會隨機洗牌，32 題 pilot 題目另有預先審查過的 wording variant / distractor pool；作答後可以開啟 AI Tutor 針對該題持續追問（Mock Exam 交卷前禁用），需要在 `.env` 設定 `AI_TUTOR_API_KEY` 才會真正連線（見 `.env.example`）；前端是 App Shell + Design Token 的產品化介面（MongoDB Atlas/Support 風格資訊層級，非複製官方素材）；新增 **Certification Readiness**（`/readiness.html`）——一個內部學習指標（`Insufficient Evidence`/`Not Ready`/`Developing`/`Nearly Ready`/`Ready`），明確標示**不是官方分數、不是及格機率**（MongoDB 沒有公開及格分數或 Domain 配分比重，見 `docs/certification-readiness-evidence.md`）。
>
> V2 第一階段 **M16 Command Trainer + Lab Framework + Docker Replica Set Lab**、**M17 Backup/Restore + Security + Performance Lab**、**M17.5 Live Docker Validation**、**M18 Incident Simulator**、**M19 Final Integration / DBA Readiness**（皆已完成，**V1 到此正式完成**）：新增與認證題庫完全分開的 **Command Trainer**（`/command-trainer.html`，30 題情境式 MongoDB 指令練習）、**Practical Labs**（`/labs.html`，4 個對著本機 Docker MongoDB 動手做的 Lab——Replica Set Operations、Backup & Restore、Security & Access Control、Query Performance）、**Incident Simulator**（`/incident-simulator.html`，4 個開放式故障情境——不是選擇題，使用者自己決定要觀察什麼、做什麼，結束後看 Post-Incident Review），最後用 **Practical DBA Report**（`/practical-readiness.html`）把題庫、Command Trainer、Labs、Incident、錯題本整合成一個 **Practical DBA Readiness** 指標（`Insufficient Evidence`/`Beginner`/`Developing`/`Nearly Ready`/`Ready`），Dashboard 也會顯示對應的 Recommended Next Action，全部本機、隔離、可重設，**不會連到任何真實/公司 MongoDB，也不會動到 `database/trainer.db`**；M17.5 與 M18 Closeout 已對真的 Docker daemon 完整驗證過所有 Lab 與 Incident 的端對端流程。詳見 [`docs/milestones.md`](docs/milestones.md)、[`docs/v1-release-summary.md`](docs/v1-release-summary.md)、[`docs/practical-labs.md`](docs/practical-labs.md)、[`docs/incident-simulator.md`](docs/incident-simulator.md)。
>
> **V1.1**：教材盤點驅動的題庫擴充（165→190 題，見 [`question-bank-expansion-plan.md`](docs/question-bank-expansion-plan.md)）之後，Practice Flow Improvement 新增 **Random Practice**（Practice 起始頁不選 Domain、直接從整個 Certification Question Bank 隨機抽題，完全沿用既有 quiz session/作答/錯題本/弱點分析/複習排程/readiness 流程，不是另一套 quiz engine），並檢查 Command Trainer 30 個 scenario 對 Practice 題庫的覆蓋缺口、只對真正缺口新增題目（190→**200** 題，見 [`command-trainer-practice-gap-analysis.md`](docs/command-trainer-practice-gap-analysis.md)）。**Command Trainer 目前標示為 Optional Practical Feature / Deferred UX Improvement**——保留現狀、不刪除、不再投入新的 UI/功能開發，主要學習流程是 Practice + Compass + Labs/Incident。

## V1 功能範圍

1. MongoDB DBA 學習主題管理
2. 題庫系統
3. Quiz 練習模式
4. 錯題紀錄
5. Weakness 弱點分析
6. 每日複習
7. Mock Exam
8. Progress Dashboard

**V1 明確不做**：Docker Lab、真實 MongoDB Cluster、AI Incident Simulator、自動修改 MongoDB、外部帳號登入、雲端部署、手機 App、Discord Bot、多人帳號/RBAC、微服務、Kubernetes。這是單人使用的本機工具，不追求正式 production 架構。（其中 Docker Lab 已在 V2 的 M16/M17 實作——見下方；仍然全部本機、隔離、不連真實 MongoDB。）

## V2（M16–M19）功能範圍

9. Command Trainer（`/command-trainer.html`）——情境式 MongoDB 指令練習，跟認證題庫完全分開
10. Practical Labs（`/labs.html`）——對著本機 Docker MongoDB 動手做：Replica Set Operations、Backup & Restore、Security & Access Control、Query Performance
11. Incident Simulator（`/incident-simulator.html`）——開放式 DBA 故障情境：Replica Set Member Down、Replication Lag、Application Connection Failure（Auth/Authz）、Slow Query / Missing Index，附 Practical DBA Evaluation（非官方分數）與 Post-Incident Review
12. Practical DBA Report（`/practical-readiness.html`）——整合上述所有來源的統一 Practical DBA Readiness 指標、Strengths/Risks/Evidence Gaps、Personalized Next Action、簡單的 7 天訓練計畫建議；Dashboard（`/dashboard.html`）也整合了精簡版摘要

**仍然明確不做**（除非另外討論範圍）：真實 MongoDB Cluster、自動修改任何非本機 Docker 的 MongoDB、外部帳號登入、雲端部署、手機 App、Discord Bot、多人帳號/RBAC、微服務、Kubernetes。

## 技術棧

- Python + **FastAPI**
- **SQLite**（標準庫 `sqlite3`，不使用 ORM）
- 純 HTML / CSS / JavaScript（不使用前端框架）：`app/static/css/{tokens,base,layout,components,pages}.css` + `app/static/js/{shell,ui}.js`（App Shell、共用元件），各頁面各自的 `*.js` 只處理該頁邏輯
- 題庫與主題以 JSON 檔案作為可版控的來源，執行時匯入 SQLite

技術選型理由見 [`docs/architecture.md`](docs/architecture.md)。

## 目錄結構

```
mongodb-dba-trainer/
├── CLAUDE.md          # 給 AI 協作用的專案指引
├── README.md          # 本檔案
├── app/                # FastAPI 應用程式
├── config/             # 集中設定（目前只有 Mock Exam 的考試規格）
├── curriculum/         # 學習主題來源 JSON
├── questions/          # 題庫來源 JSON
├── command_trainer/    # M16A Command Trainer 情境題來源 JSON
├── labs/               # M16B/M17 Lab 定義來源 JSON
├── incidents/          # M18 Incident Simulator 情境定義來源 JSON
├── docker/             # M16C/M17/M18 Docker 環境（replica-set/ + security-lab/）
├── scripts/            # 開發輔助工具（dev_server.py：PID-scoped 的測試 server 啟停）
├── progress/           # 進度匯出/備份檔
├── database/           # SQLite schema 與資料庫檔
├── tests/              # pytest 測試
└── docs/                # 架構、資料模型、開發里程碑文件
```

## 文件索引

- [`docs/v1-release-summary.md`](docs/v1-release-summary.md) — **V1 正式收尾總結**：功能總覽、架構、milestone 一覽、測試/Docker 驗證現況、schema、已知限制、M20+ 方向
- [`docs/architecture.md`](docs/architecture.md) — 系統架構與技術選型理由
- [`docs/data-model.md`](docs/data-model.md) — 資料表設計說明
- [`database/schema.sql`](database/schema.sql) — SQLite 資料表定義
- [`docs/milestones.md`](docs/milestones.md) — V1 開發順序與各階段驗收標準
- [`docs/certification-sources.md`](docs/certification-sources.md) / [`docs/certification-objective-map.md`](docs/certification-objective-map.md) / [`docs/certification-coverage-gap.md`](docs/certification-coverage-gap.md) — M9 官方考試範圍調查與 Objective Coverage 現況
- [`docs/curriculum-migration-plan.md`](docs/curriculum-migration-plan.md) — M10 Curriculum Expansion 的規劃與實際執行結果
- [`docs/question-provenance-audit.md`](docs/question-provenance-audit.md) / [`docs/question-source-index.md`](docs/question-source-index.md) — M11 題庫來源稽核與 Objective → Question → Source 查表
- [`docs/question-variation-review.md`](docs/question-variation-review.md) — M12 pilot variant 人工品質檢查紀錄
- [`docs/certification-readiness-evidence.md`](docs/certification-readiness-evidence.md) / [`docs/readiness-model.md`](docs/readiness-model.md) — M15 官方及格分數/配分調查紀錄與 Readiness 內部公式設計理由
- [`docs/practical-labs.md`](docs/practical-labs.md) — M16/M17 Practical Labs 架構、Docker 環境設定、reset 方式、疑難排解
- [`docs/incident-simulator.md`](docs/incident-simulator.md) — M18 Incident Engine 架構、Practical DBA Evaluation 模型、跟 Lab Framework 共用了什麼

## 如何啟動

```bash
pip install -r requirements.txt
python -m app.db.init_db     # 建立 database/trainer.db
python -m app.db.seed        # 匯入 curriculum/、questions/ 的 JSON
uvicorn app.main:app --reload
```

若要啟用 AI Tutor（M13），複製 `.env.example` 為 `.env` 並填入真實的 `AI_TUTOR_API_KEY`（Anthropic API key）；沒有設定的話 AI Tutor 會誠實顯示「AI Tutor is temporarily unavailable」，不影響其他功能。

開啟 http://127.0.0.1:8000/dashboard.html 看整體準備進度，http://127.0.0.1:8000/readiness.html 看 Certification Readiness 詳細分析，http://127.0.0.1:8000/index.html 開始 Quiz，
http://127.0.0.1:8000/mistakes.html 看錯題本，http://127.0.0.1:8000/weakness.html 看弱點分析，
http://127.0.0.1:8000/review.html 看每日複習，http://127.0.0.1:8000/mock-exam.html 開始 Mock Exam，
http://127.0.0.1:8000/docs 看互動式 API 文件。

Mock Exam 的考試規格（題數、時限等）在 [`config/exam_profile.json`](config/exam_profile.json)，可直接編輯調整。

http://127.0.0.1:8000/labs.html 看 Practical Labs 目錄（Command Trainer + 4 個 Docker Lab），http://127.0.0.1:8000/incident-simulator.html 看 Incident Simulator（4 個開放式故障情境），http://127.0.0.1:8000/practical-readiness.html 看整合以上所有來源的 Practical DBA Report。Docker 相關頁面需要本機安裝並啟動 Docker Desktop（或其他提供 `docker`/`docker compose` CLI 的環境）；沒有 Docker 時，這些頁面會顯示「Docker Unavailable」而不是報錯，Command Trainer 與其他既有功能不受影響。詳細設定與疑難排解見 [`docs/practical-labs.md`](docs/practical-labs.md) 與 [`docs/incident-simulator.md`](docs/incident-simulator.md)。

開發時若要手動啟動測試用的 server，用 `python -m scripts.dev_server start`（背景啟動，PID 記在 `scripts/.dev-server.pid`）/ `python -m scripts.dev_server stop`（只停止這個 PID，不會影響本機其他 Python 程式）——不要用 Windows 內建、依行程名稱做廣域比對的關閉指令（例如 `taskkill` 搭配 `/IM` 參數），那會連本機其他無關的 Python 程式一起關掉。

**V1（M0–M19，含 M17.5）到此全部正式完成**，見 [`docs/v1-release-summary.md`](docs/v1-release-summary.md)。之後若要繼續（M20+），需要另外規劃與確認範圍，不在目前的 `docs/milestones.md` 範圍內。
