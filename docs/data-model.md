# 資料模型（V1）

完整 SQL 定義見 [`database/schema.sql`](../database/schema.sql)。這份文件說明各資料表的用途與關聯。

## 實體關聯總覽

```
topics 1───N questions 1───N quiz_session_answers N───1 quiz_sessions
                  │
                  └──1───0/1 mistake_book
```

## 資料表說明

| 資料表 | 用途 | 對應功能 |
|---|---|---|
| `topics` | MongoDB DBA 考試大綱的學習主題（例如 Security、High Availability、Backup & Recovery） | 主題管理 |
| `questions` | 題庫本體，含選項、正解、解析 | 題庫系統 |
| `quiz_sessions` | 一次作答場次（練習 / 每日複習 / 模擬考） | Quiz 練習、每日複習、Mock Exam |
| `quiz_session_answers` | 每題的作答結果，是所有分析功能的原始資料來源；同一 session 對同一題只保留最新一次作答 | Quiz 練習、錯題紀錄、Weakness 分析、Mock Exam |
| `mistake_book` | 每題最多一筆，記錄錯誤次數、是否已掌握、下次複習日期 | 錯題紀錄、每日複習排程 |
| `topic_stats`（View） | 由 `quiz_session_answers` 即時彙總出的主題正確率，不落地儲存，避免資料重複 | Weakness 分析、Progress Dashboard |
| `tutor_conversations`（M13 新增） | 一次「針對某題」的 AI Tutor 多輪對話，以 `(quiz_session_id, question_id)` 唯一 | AI Tutor |
| `tutor_messages`（M13 新增） | 對話裡的單則訊息（`role` 是 `user`／`assistant`） | AI Tutor |

## 設計理由

- **不另外建立 `progress` 或 `weakness` 資料表**：這兩個功能都可以從 `quiz_session_answers` 用 SQL 彙總算出（見 `topic_stats` view），V1 階段先用 View 呈現，避免維護重複的統計資料表。如果之後效能有問題，再考慮改成落地表 + 排程更新。
- **`mistake_book` 用 `question_id` 當 primary key**：一題只會有一筆錯題狀態，`next_review_due` 欄位是最簡單的間隔複習（spaced repetition）機制，先不做複雜的 SM-2 演算法。排程規則（答錯 +1 天、答對依連續答對次數 +3/+7/+14/+30 天）見 `app/services/review_schedule.py`，是純函式、不依賴資料庫，方便測試。
- **`mistake_book.consecutive_correct`**（M6 新增）：記錄在複習中連續答對的次數，答錯即歸零。同時驅動兩件事——下次複習間隔，以及是否自動判定為 Mastered（達到 3 次）。沒有另外加 `review_count` 欄位，因為排程與 Mastered 判定只需要「連續」這個數字，不需要知道總共複習過幾次。
- **`quiz_sessions.time_limit_seconds`**（M7 新增，只有 `mode = mock_exam` 會用到）：開考當下把 `config/exam_profile.json` 的 `time_limit_minutes` 換算成秒數存下來，這樣就算之後改了設定檔，已經在考的這一場時限也不會被改變；deadline 永遠是 `started_at + time_limit_seconds`，由 server 端算，前端 reload 不會影響。
- **`quiz_session_answers` 對 `(session_id, question_id)` 的唯一索引**（M7 新增）：Mock Exam 需要讓使用者在交卷前用 Previous/Next 來回修改答案。改成唯一索引 + `INSERT ... ON CONFLICT DO UPDATE` 後，同一題只會保留最後一次作答，不會因為反覆修改而讓 `quiz_session_answers` 出現同一題的多筆紀錄（進而讓「答對題數」等統計失真）。這個索引不影響 practice / weak_review / daily_review，因為那幾個模式的既有 UI 本來就不會回頭改同一題的答案。
- **`options_json` / `correct_answer_json` / `selected_answer_json` 用 JSON 字串儲存**：題目選項數量不固定、可能是單選或多選，用 JSON array 比另外開 `question_options` 正規化表格更簡單，符合 V1「避免過度複雜」的原則。
- **`quiz_sessions.topic_id` 允許 NULL**：代表混合全主題練習或模擬考，不侵入單一主題的語意。
- **`questions.question_code`**：對應題庫來源 JSON 的 `question_id`（例如 `"SEC-001"`），供人類辨識與跨檔案追蹤，DB 內部仍以 `id` (INTEGER) 當 primary key / foreign key。
- **`questions.wrong_answer_explanations_json`**：JSON object，key 為選項 index（字串），value 為該選項為什麼錯的中文說明；Quiz 作答後連同 `explanation` 一起顯示，讓使用者理解每個選項。
- **`questions.keywords_json`**：JSON array，記錄該題涉及的關鍵字（例如 `["replica set", "election"]`），V1 先只儲存、不做搜尋功能。
- **Domain 與 Topic 的對應**：使用者介面上的「選擇 Domain」對應 `topics.category`（例如 Architecture、Replication、Security、Indexing、Backup、Performance），`topics.name` 則是該 domain 底下更細的主題名稱。V1 資料量小，先維持每個 domain 一個 topic，之後可在同一 category 下新增多個 topic 而不需改架構。

## AI Tutor（M13 起）

`tutor_conversations` / `tutor_messages` 是 M13 新增的兩個資料表（idempotent 的 `CREATE TABLE IF NOT EXISTS`，見 `app/db/migrations/m13_add_tutor_tables.py`），只保存使用者與 AI 的對話內容本身，不落地儲存 MongoDB 官方文件全文——`source_refs` 全程只是引用連結，AI Tutor 不會在 runtime 抓取這些連結的實際內容（見下方說明）。

- **Conversation identity：`(quiz_session_id, question_id)` 唯一**：同一場 session 裡回到同一題會 resume 同一個 conversation（`idx_tutor_conversations_session_question` 唯一索引保證），不同題目、或不同 session 裡答同一題，都會是新的 conversation。這個設計刻意避免「同一題但不同場次的作答結果/呈現內容不一致」造成 grounding 矛盾。
- **Grounding 完全由後端組裝**（`app/services/ai_tutor.build_tutor_context()`），不接受任何前端傳入的 correct_answer / source_refs / verification_status：從 `questions` 表查正解與解析，從 `questions/*.json`（透過新增的 `app/services/curriculum.load_all_questions()`）查 `objective_id`/`source_type`/`source_refs`/`verification_status`，從 `certification_objectives.json` 查 `domain`/`topic`/`certification_relevance`，並用 `app/services/question_variation.build_presentation()` 帶入該 session 的 `variation_seed` 還原使用者當時實際看到的題目 wording／選項順序（`variation_seed IS NULL` 的舊 session 一樣能正常 fallback 成 canonical 呈現，跟 M12 的邏輯完全一致）。
- **AI 不會覆寫正式答案**：Tutor 的回覆只存進 `tutor_messages`，`questions` 表的正解/解析不會被這個對話影響。
- **不 runtime fetch 外部文件**：`source_refs` 只當成引用連結顯示，不會在對話當下被抓取內容塞進 prompt——這是刻意的設計決定，直接避開 M11 research 階段觀察到的「WebFetch 疑似遇到 prompt injection」風險，因為 Tutor 根本不對外抓取任何網頁。
- **Provider 抽象化**：`app/services/ai_tutor.py` 定義 `TutorProvider` 介面，目前只接一個真正可用的 provider（`AnthropicTutorProvider`，只用標準庫 `urllib`，不需要新增套件依賴），另外提供 `FakeTutorProvider`（pytest 用）與 `UnavailableTutorProvider`（沒有設定 `AI_TUTOR_API_KEY` 時的預設值，直接回報「尚未設定」，不會嘗試連線）。API key 一律從環境變數（或選用的 `.env`，見 `.env.example`）讀取，不寫死在程式碼裡，也不會出現在任何 API 回應或 log 裡。
- **Mock Exam 期間封鎖**：`app/routers/tutor.py` 的 `_assert_mock_exam_allows_tutor()` 檢查該 session 是否為 `mode = mock_exam` 且尚未交卷（`finished_at IS NULL`），是的話一律回 403，避免透過 Tutor 洩題；交卷後（`finished_at` 不為 NULL）才開放。
- **送給模型的訊息歷史有上限**（`app/services/ai_tutor.trim_history()`，預設最近 20 則），DB 保留完整歷史，避免每輪對話都把整個對話史送給模型、無限累積 token。

## Question Presentation Variation（M12 起）

`quiz_sessions` 新增 `variation_seed INTEGER`（nullable）、`mistake_book` 新增 `last_variant_index INTEGER`（nullable），兩者都是 idempotent 的 `ALTER TABLE ADD COLUMN`（見 `app/db/migrations/m12_add_variation_columns.py`），不影響既有資料列。

- **`quiz_sessions.variation_seed`**：這場 session 建立時隨機產生一個整數，之後這場 session 裡每一題「用哪個 wording variant、選項洗牌後的順序、（pilot 題目）用哪些 distractor」都是用 `(variation_seed, question_code)` 當種子、透過 `app/services/question_variation.build_presentation()` **當場算出來**，不會另外存一份算好的呈現內容。這樣設計的好處：reload 頁面、Mock Exam 交卷後的逐題詳解，都只要重新呼叫同一個函式、帶同一個 `variation_seed`，就能得到跟原本一模一樣的呈現，不需要額外的 `presentation_json` 或 variant 關聯表。
- **`variation_seed IS NULL`**：代表 M12 之前建立的舊 session（或任何沒有走過新流程的 session）。`build_presentation()` 遇到 `variation_seed=None` 會直接回傳 Base Question 的原始內容與原始選項順序，等同 M12 之前的行為——這是刻意的 backward-compat fallback，不需要對舊資料做任何轉換。
- **`mistake_book.last_variant_index`**：只有 Daily Review（`mode == "daily_review"`）會讀寫這個欄位，記錄上次呈現這一題時選中的 question wording variant index（0 = base wording），下次呈現同一題時盡量避開，降低使用者靠背 wording 過關的機率。這是唯一需要跨 session 持久化的 variation 狀態，其餘（洗牌後順序、distractor 選擇）都不需要持久化，靠 `(variation_seed, question_code)` 現算即可。
- **正確性判定不依賴選項在資料庫裡的原始（canonical）順序**：`app/routers/quiz.py` 的 `submit_answer()` 一律用該 session 的 `variation_seed` 重新算出「使用者當時實際看到的呈現」，比對的是這次呈現座標系裡的正解位置，不是 `questions.correct_answer_json` 的原始 index。詳見 [`question-variation-review.md`](question-variation-review.md) 與 `app/services/question_variation.py` 的模組說明。
- **Wording variant / distractor pool 只存在 JSON**（`questions/variants/pilot.json`），不落地進 SQLite——原因跟 M10/M11 的 certification metadata 一樣：這些內容只有「開發期人工撰寫、runtime 挑選」的需求，不需要用 SQL 查詢，加進資料庫只是徒增複雜度。

## Curriculum JSON 結構（M10 起）

`database/schema.sql` 的 `topics` 表結構在 M10 **沒有變動**（仍然只有 `code`/`name`/`category`/`exam_weight`/`description`/`order_index`），但它的來源檔 `curriculum/topics.json` 從「6 個 topic 的扁平陣列」改成「Domain → Topic 的巢狀結構」，用來承載 M9 建立的 Official Objective Mapping：

```json
[
  {
    "domain_id": "replication",
    "domain": "Replication",
    "category": "Replication",
    "domain_order": 2,
    "topics": [
      {
        "topic_id": "REPL-1",
        "topic": "Replication",
        "description": "...",
        "exam_weight": null,
        "order_index": 2,
        "legacy": true,
        "objective_ids": ["DBA-REPL-001", "DBA-REPL-002", "DBA-REPL-003"],
        "certification_relevance": "official_learning_path"
      }
    ]
  }
]
```

- `domain_id`、`objective_ids`、`certification_relevance`、`legacy` 是**只存在於 JSON、不寫進 SQLite** 的 certification metadata。`app/db/seed.py` 的 `_load_topics()` 會把巢狀結構攤平，只把 `topic_id → code`、`topic → name`、`category`、`exam_weight`、`description`、`order_index` 六個欄位寫入 `topics` 表，其餘欄位只給 `app/services/curriculum.py` 的驗證與 Coverage 計算使用。沒有把這些欄位加進資料庫的原因：Coverage 計算只需要比對兩份 JSON（`certification_objectives.json` 與 `question_objective_map.json`），不需要 SQL 查詢，符合 CLAUDE.md「不要為了理論完整度大幅重寫整個資料庫」的原則。
- `legacy: true` 的 6 個 topic（`ARCH-1`/`REPL-1`/`SEC-1`/`IDX-1`/`BKUP-1`/`PERF-1`）是 M0-M8 就存在、目前實際持有題目與作答歷史的 topic，`code`/`name`/`category`/`order_index` 完全未變動。它們的 `objective_ids` 是**從 `curriculum/question_objective_map.json` 反推**（該 topic 底下現有題目實際對應到哪些 objective_id 的聯集），不是憑空指定的，例如 `PERF-1` 的 `objective_ids` 包含 `DBA-IDX-002`，是因為現有題目 `PERF-002` 被 M9 判定為 Medium confidence 對應到 `DBA-IDX-002`（見 `question-objective-gap.md`）。
- `legacy: false` 的 24 個 topic 是 M10 新增、目前 0 題的「官方分類佔位」，`topic_id` 採用可讀的 kebab-case（例如 `sharding-fundamentals`），跟 `code`（`topics.code` 欄位）共用同一個字串。同一個 Domain 底下可能同時有 1 個 legacy topic 跟數個新 topic 並存（例如 Replication domain 底下有 `REPL-1`(legacy) 跟 `replication-architecture`/`replication-elections`/`replication-read-write`(新)）——這是刻意設計，理由見 [`curriculum-migration-plan.md`](curriculum-migration-plan.md) 的「M10 執行結果」一節。
- 因為同一個 objective_id 可能同時被 legacy topic 跟新 topic 引用（上一點的例子），`app/services/curriculum.py` 的 Coverage 計算刻意不透過 `topics.json` 的 `objective_ids` 反查，而是直接比對 `certification_objectives.json`（31 個官方 objective，含各自的 `domain`）跟 `question_objective_map.json`（題目到 objective_id 的對應），避免同一份題目因為 topic 歸屬的重疊被重複列為「覆蓋」或漏算。

## 題庫來源（`questions/` 目錄）與資料庫的關係

`questions/` 目錄存放人類可讀、可版控的題庫來源檔（JSON），`curriculum/` 目錄存放主題定義來源檔。實際執行時由一個匯入腳本（`app/db/seed.py`，尚未實作）讀取這些檔案並寫入 `database/trainer.db`。這樣設計的好處：

- 題庫可以用文字編輯器直接編修、用 git 追蹤變化
- SQLite 檔案本身不需要進版控（可加入 `.gitignore`）
- 之後若要換掉儲存方式，來源資料不受影響
