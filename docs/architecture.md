# 系統架構（V1）

## 整體架構

```
┌─────────────────────────────────────────────┐
│  Browser (單機使用，localhost)                 │
│  HTML + CSS + Vanilla JS                      │
│  （Quiz 作答畫面 / Dashboard / 錯題本 UI）        │
└───────────────────┬───────────────────────────┘
                     │ HTTP (JSON)
┌───────────────────▼───────────────────────────┐
│  app/  — FastAPI                              │
│  ├─ 路由：topics / questions / quiz / progress │
│  ├─ 業務邏輯：出題、判分、弱點計算、複習排程        │
│  └─ 靜態檔案服務（前端 HTML/CSS/JS 直接由此提供）  │
└───────────────────┬───────────────────────────┘
                     │ SQL (sqlite3)
┌───────────────────▼───────────────────────────┐
│  database/trainer.db  — SQLite 單檔資料庫       │
└─────────────────────────────────────────────┘

來源內容（版控用，非執行時直接讀取）：
  curriculum/  — 主題定義 JSON（考試大綱）
  questions/   — 題庫來源 JSON
      │
      └─ app/db/seed.py（匯入腳本）寫入 → database/trainer.db
```

## 技術選型與理由

| 項目 | 選擇 | 理由 |
|---|---|---|
| 後端框架 | **FastAPI** | 內建 request/response 型別驗證（Pydantic），適合題庫、作答這種結構化資料；自帶 `/docs` 互動式 API 文件，方便個人除錯，不需要額外裝套件 |
| 資料庫 | **SQLite**，用標準庫 `sqlite3`，不上 ORM | 單機個人工具、單一使用者，不需要 SQLAlchemy 這類 ORM 的複雜度；直接寫 SQL 更直觀、好除錯 |
| 前端 | 純 **HTML/CSS/JavaScript**，由 FastAPI 的 `StaticFiles` 提供 | 不需要 React/Vue 這類前端框架與建置流程，個人工具追求可讀、可直接修改 |
| 題庫/主題儲存格式 | **JSON 檔（來源）+ SQLite（執行時）** | JSON 方便手動編輯、加題、用 git 追蹤異動；SQLite 方便查詢、統計、排程 |
| 套件管理 | `requirements.txt`（不用 Poetry/uv 等額外工具） | 保持依賴最小化，安裝門檻低 |

## 目錄職責

| 目錄 | 職責 |
|---|---|
| `app/` | FastAPI 應用程式本體：路由、業務邏輯、靜態前端檔案、DB 存取層 |
| `curriculum/` | 主題大綱來源檔（JSON），對應 MongoDB Associate DBA 考試分類 |
| `questions/` | 題庫來源檔（JSON），依主題分檔存放 |
| `database/` | `schema.sql`（資料表定義）與執行時產生的 `trainer.db`（不進版控） |
| `progress/` | 使用者進度的匯出/備份檔（例如每週進度快照 JSON），非主要儲存位置——主要資料在 `database/trainer.db` |
| `tests/` | pytest 測試，涵蓋出題邏輯、判分、弱點計算、複習排程等純邏輯函式 |
| `docs/` | 架構、資料模型、開發里程碑等設計文件 |

## 明確排除（V1 不做）

Docker Lab、真實 MongoDB Cluster、AI Incident Simulator、自動修改 MongoDB、外部帳號登入、雲端部署、手機 App、Discord Bot、多人帳號/RBAC、微服務、Kubernetes。這些若未來需要，屬於 V2+ 的獨立規劃，不影響 V1 的架構決策。
