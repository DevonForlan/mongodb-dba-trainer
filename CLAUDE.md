# CLAUDE.md

給未來在這個 repo 裡工作的 Claude Code session 的專案指引。

## 專案是什麼

個人使用的 MongoDB Associate DBA 認證準備工具。單人使用，不是給多人團隊或正式 production 用的系統。詳細背景見 [`README.md`](README.md)，架構決策見 [`docs/architecture.md`](docs/architecture.md)。

## 目前狀態

M1–M8（V1 規劃的全部功能）已完成。開發順序見 [`docs/milestones.md`](docs/milestones.md)。之後若有新工作，屬於 V2+ 規劃，需要另外討論範圍，不要預設延續 V1 的順序。

## 技術邊界（重要，不要偏離）

- 後端：FastAPI。不要引入 Django、Flask-替代方案討論已結束，不要再改框架。
- 資料庫：SQLite，用標準庫 `sqlite3` 直寫 SQL。**不要引入 SQLAlchemy 或其他 ORM** ——這是個人工具，直接寫 SQL 更簡單好懂。
- 前端：純 HTML/CSS/JavaScript，由 FastAPI 的 `StaticFiles` 提供。**不要引入 React/Vue/Svelte** 等前端框架或建置流程（webpack/vite）。
- 套件管理：`requirements.txt` 即可，不要引入 Poetry/uv/pipenv。

## 明確不做的功能（V1 及可預見的未來都不做，除非使用者主動要求）

Docker Lab、真實 MongoDB Cluster、AI Incident Simulator、自動修改 MongoDB、外部帳號登入（OAuth 等）、雲端部署、手機 App、Discord Bot、多人帳號/RBAC、微服務拆分、Kubernetes。

看到這些關鍵字出現在需求裡時，先跟使用者確認是否真的要擴大範圍，不要預設實作。

## 資料設計原則

- 題庫、主題內容以 JSON 檔案存放在 `curriculum/` 與 `questions/`，作為人類可讀、可版控的來源；執行時才匯入 SQLite（`database/trainer.db`，不進版控）。
- 統計類資料（弱點分析、進度）優先用 SQL View 從原始作答紀錄即時算出，不另建重複的彙總表，除非有實際效能問題。
- 完整資料表定義見 [`database/schema.sql`](database/schema.sql)，設計理由見 [`docs/data-model.md`](docs/data-model.md)。異動資料表結構時，兩份文件要一起更新。

## 開發風格

- 這是個人工具，不需要為假設的未來需求（多人、雲端、正式上線）預先設計彈性。功能夠用就好，避免過度抽象化。
- 新增題目或主題時，優先透過編輯 `curriculum/`、`questions/` 底下的 JSON 檔案，而不是直接寫 SQL insert。
