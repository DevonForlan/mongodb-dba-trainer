# progress/

**不是**主要資料儲存位置——使用者的作答紀錄、進度、錯題本都存在 `database/trainer.db`（見 [`docs/data-model.md`](../docs/data-model.md)）。

這個目錄用來放定期匯出的進度快照或備份（例如 `2026-08-25-snapshot.json`），方便：

- 在不同機器間搬移進度，不用整份 SQLite 檔案
- 保留歷史存檔，即使之後改資料庫結構也不會遺失重要數據

匯出功能屬於 V1 之後的加值功能，目前尚未實作。
