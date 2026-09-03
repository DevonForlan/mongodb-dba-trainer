# curriculum/

存放 MongoDB Associate DBA 考試大綱的主題定義，每個主題一筆，格式對應 [`database/schema.sql`](../database/schema.sql) 的 `topics` 表。

目前實際內容：`topics.json`，一個陣列檔案，內含 6 個主題（Architecture / Replication / Security / Indexing / Backup / Performance），由 `app/db/seed.py` 匯入。

格式：

```json
{
  "code": "SEC-1",
  "name": "Authentication & Authorization",
  "category": "Security",
  "exam_weight": 15.0,
  "description": "使用者驗證機制、角色權限設計",
  "order_index": 1
}
```

可以每個主題一個檔案（例如 `security-1.json`），或整個大綱放一個 `topics.json` 陣列——待 M1 實作匯入腳本時決定，兩種都很簡單。
