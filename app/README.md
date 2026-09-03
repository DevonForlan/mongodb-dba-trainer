# app/

FastAPI 應用程式本體（M1–M4 已實作，見 [`docs/milestones.md`](../docs/milestones.md)）。

實際結構：

```
app/
├── main.py              # FastAPI app 進入點，掛載 routers 與 static/
├── db/
│   ├── connection.py     # sqlite3 連線管理
│   ├── init_db.py        # 依 database/schema.sql 建立 trainer.db
│   └── seed.py           # 讀取 curriculum/、questions/ 的 JSON 並匯入 database/trainer.db
├── routers/
│   ├── topics.py          # GET /api/domains, /api/topics
│   ├── quiz.py             # POST /api/quiz/start, /answer, /finish
│   └── mistakes.py         # GET /api/mistakes, PATCH /api/mistakes/{id}
└── static/                # 前端 HTML/CSS/JS：index.html（Quiz）、mistakes.html（錯題本）
```

尚未實作：`app/routers/questions.py`（單題詳情 API，目前題目資料透過 quiz 流程取得，尚無獨立需求）、progress 相關 API（M5 之後）。

架構理由見 [`docs/architecture.md`](../docs/architecture.md)。
