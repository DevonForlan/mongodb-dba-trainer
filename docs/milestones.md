# V1 開發 Milestone

依「先能跑、再擴充」的順序排列，每個 milestone 結束時應有可驗證的成果（跑得起來、有資料、看得到畫面）。

## M0 — 專案規劃（已完成）

- 目錄結構、README、CLAUDE.md、架構文件、資料模型、milestone 規劃

## M1 — 資料層基礎（已完成）

- 建立 `database/schema.sql` 對應的 SQLite 初始化腳本（`app/db/init_db.py`）
- `curriculum/topics.json`：6 個主題，對應 Architecture / Replication / Security / Indexing / Backup / Performance 六個 domain
- `questions/*.json`：20 題（依 domain 分檔），涵蓋 Single Choice 與 Multiple Choice
- 匯入腳本 `app/db/seed.py`：讀取 JSON → upsert 進 `trainer.db`（可重複執行）
- 驗收標準：執行匯入腳本後，可用 SQL 查出主題與題目 ✅

## M2 — 題庫系統 API（已完成）

- FastAPI 專案骨架（`app/main.py`）
- API：`GET /api/domains`、`GET /api/topics`
- 驗收標準：`/docs` 可互動測試上述 API ✅

## M3 — Quiz 練習模式（核心迴圈）（已完成）

- API：`POST /api/quiz/start`、`POST /api/quiz/{id}/answer`、`POST /api/quiz/{id}/finish`
- 前端頁面 `app/static/index.html` + `app.js`：選 Domain → 選題數 → 逐題作答 → 看 Correct/Incorrect 與中文解析 → 看總分
- 驗收標準：能在瀏覽器完成一次完整練習並看到分數 ✅

## M4 — 錯題紀錄（已完成）

- 作答錯誤時自動寫入/更新 `mistake_book`（`app/routers/quiz.py`）
- API `GET /api/mistakes`、`PATCH /api/mistakes/{question_id}` + 頁面 `app/static/mistakes.html`：列出錯題、標記已掌握
- 驗收標準：故意答錯幾題後，錯題本能正確顯示 ✅

## M5 — Weakness 弱點分析（已完成）

- 沿用既有 `topic_stats` view 算整體正確率，另外查 `quiz_session_answers`（最近表現）與
  `mistake_book`（是否重複答錯）補齊訊號，算出可解釋的 `weakness_score`（0~100，見
  `app/services/weakness.py`）
- API：`GET /api/stats/topics`（全部主題，含 attempted/correct/accuracy/weakness_score/level）、
  `GET /api/stats/weaknesses`（只回傳 Weak/Moderate 的主題）
- 頁面 `app/static/weakness.html` + `weakness.js`：長條圖 + 表格呈現各主題弱點，
  並提供「Review Weak Areas」按鈕（取 weakness_score 最高的 3 個主題，最多抽 10 題，
  重用 `POST /api/quiz/start` 與既有 Quiz 作答流程，不是另一套 Quiz Engine）
- `pytest`：`tests/test_weakness.py` 涵蓋樣本數過少不可判定為最高等級弱點、
  0 題作答必須是 Not Enough Data 而非 Strong 等情境
- 驗收標準：做完幾場練習後，能看出哪個主題正確率偏低 ✅

## M6 — 每日複習（已完成）

- `mistake_book` 新增 `consecutive_correct` 欄位（沿用既有 `mastered`／`next_review_due`／
  `last_reviewed_at`，不需要 `review_count`，排程與 Mastered 判定都只靠 `consecutive_correct`）
- 簡單、透明的排程規則（`app/services/review_schedule.py`，純函式）：
  答錯一律 +1 天且 streak 歸零；答對依 streak 查表 +3 / +7 / +14 天，第 4 次以後固定 +30 天；
  streak 達 3 視為 Mastered
- API：`GET /api/review/today`（今天到期、且未 Mastered 的錯題清單）、
  `POST /api/review/start`（`mode = daily_review`，內部直接呼叫 `quiz.py` 既有的
  `start_quiz`，不是另一套答題流程）
- Daily Review 作答沿用既有 `/api/quiz/{id}/answer`：答對會依 streak 推進
  `next_review_due` 並在達門檻時自動設定 `mastered`（人工標記的 mastered 不會被答對次數不足而撤銷，
  只有再次答錯才會撤銷）
- 頁面 `app/static/review.html` + `review.js`：顯示今日到期題數與清單（Domain/Topic/Due
  Date/Status），到期數為 0 時顯示提示文字並導向 Weakness 頁面的 Review Weak Areas
- `pytest`：`tests/test_review_schedule.py` 涵蓋 spec 列出的 9 個情境，全部只測純函式、不碰 DB
- 驗收標準：答對後 `next_review_due` 會往後推，答錯會提前（+1 天）✅

## M7 — Mock Exam（已完成）

- 考試規格集中放在 `config/exam_profile.json`（`app/config.py` 讀取），不寫死在 API／前端 JS；
  `actual_question_count = min(configured, available)`，題庫不足時前端會誠實顯示
  「X questions available / Y configured」，不會重複抽題湊數
- `quiz_sessions` 加一欄 `time_limit_seconds`；`quiz_session_answers` 對
  `(session_id, question_id)` 加唯一索引，讓同一題可以修改答案而不是一直 append
- 考試期間（`mode == "mock_exam"`）作答不會回傳正解／解析，交卷後才計分、才能查看詳解；
  Timer 的 deadline 一律從 server 端 `started_at` + `time_limit_seconds` 算，
  reload 不會重置，逾時後 server 端會擋下後續作答並自動標記結束
- API：`GET /api/mock-exam/config`、`POST /api/mock-exam/start`、
  `GET /api/mock-exam/{id}/status`、`POST /api/mock-exam/{id}/finish`、
  `GET /api/mock-exam/{id}/review`、`GET /api/mock-exam/history`
- 頁面 `app/static/mock-exam.html` + `mock-exam.js`（考試導覽、倒數計時、
  Previous/Next、題號導覽、未作答提醒）、`mock-result.html` + `mock-result.js`
  （總分、Domain Breakdown、逐題詳解）
- `pytest`：`tests/test_mock_exam.py`（temporary SQLite fixture，不碰真實
  `trainer.db`）+ `tests/test_exam_timing.py`（純函式）
- 驗收標準：能跑一場完整模擬考並得到成績單 ✅

## M8 — Progress Dashboard（已完成）

- `GET /api/dashboard/summary`（`app/routers/dashboard.py`）把既有資料彙整成一個回應：
  總練習量與整體正確率（只算已交卷的 session）、`app/routers/stats.py` 的
  `build_topic_stats()` 弱點總覽、`app/routers/review.py` 的 `_due_items()` 今日複習
  待辦數、錯題本 Active/Learning/Mastered 分布、最近 5 場 Mock Exam 歷史。
  Dashboard 完全不重算統計邏輯，只重用既有函式再排版
- 頁面 `app/static/dashboard.html` + `dashboard.js`：長條圖（沿用 Weakness 頁樣式）+
  總覽數字卡片 + 最近模擬考小表格，nav 加在最前面
- `pytest`：`tests/test_dashboard.py`，並把 Mock Exam 測試共用的 `temp_db` fixture
  抽到 `tests/conftest.py`，兩邊都用同一份、不碰真實 `trainer.db`
- 驗收標準：打開首頁就能一目了然目前準備進度 ✅（技術說明：`/` 首頁目前仍是 Quiz
  頁面沒有改動，Dashboard 是新頁面 `/dashboard.html`，導覽列已放在最前面；若之後想讓
  `/` 直接是 Dashboard，屬於之後可以再做的小調整）

## M9 — Official Objective Mapping（研究／規劃完成，V1 之後的範圍）

V1（M0–M8）之後的新階段，目的是建立官方考試範圍的 Ground Truth，供之後題庫擴充參考，**這階段沒有新增題目、沒有改 app 程式碼、沒有改 schema**。

- [`docs/certification-sources.md`](certification-sources.md)：官方來源調查紀錄，包含技術限制（`learn.mongodb.com` 是 JS SPA，讀不到實際內容）與 Official Source Conflict（考試名稱新舊版本、題數 60/66/75/132 各方不一致）
- [`docs/certification-objective-map.md`](certification-objective-map.md) + [`curriculum/certification_objectives.json`](../curriculum/certification_objectives.json)：10 個 Domain、31 個 Objective 的 Domain→Topic→Objective→Subtopic 對照，每個 Objective 都標 `exam_objective` / `official_learning_path` / `supporting_documentation` / `NEEDS_VERIFICATION` 四級來源可信度
- [`docs/question-objective-gap.md`](question-objective-gap.md) + [`curriculum/question_objective_map.json`](../curriculum/question_objective_map.json)：現有 20 題逐題對應到 objective_id
- [`docs/certification-coverage-gap.md`](certification-coverage-gap.md)：Objective Coverage 54.8%（17/31），兩個唯一確認的 `exam_objective`（Sharding、Index/Query Performance）目前皆 0 題覆蓋
- [`docs/curriculum-migration-plan.md`](curriculum-migration-plan.md)：建議新增 CRUD / Sharding / Server & Cluster Administration / Monitoring & Diagnostics 4 個 Domain 的規劃（**規劃，未執行**），現有 6 個 Domain 與既有題庫/trainer.db 資料完全不受影響
- `pytest`：`tests/test_certification_objectives.py`，純驗證 JSON 結構完整性（objective_id 唯一、來源合法、question mapping 對得到存在的 objective 等），不碰 DB
- 驗收標準：本階段完成後先向使用者報告，**不自動進入 M10**

## M10 — Curriculum Expansion（已完成）

把 M9 的 Certification Objective Map 正式落實到 `curriculum/topics.json` 的 Domain → Topic 結構，**不新增題目**（M11 才做）、**不修改 SQLite schema**。

- `curriculum/topics.json` 從扁平的 6 個 topic 改成 Domain → Topic 巢狀結構，**Domain 從 6 個擴展到 10 個**（新增 CRUD Operations & Data Modeling、Sharding、Server & Cluster Administration、Monitoring & Diagnostics），**Topic 從 6 個擴展到 30 個**（既有 6 個 legacy topic 完全不動，新增 24 個對應官方 objective 粒度的新 topic）。詳細設計理由與跟 M9 規劃的差異見 [`curriculum-migration-plan.md`](curriculum-migration-plan.md) 的「M10 執行結果」一節
- `app/services/curriculum.py`（新增）：純資料/函式層級的 curriculum 載入、結構驗證（`validate_curriculum()`）、Certification Objective Coverage 計算（`compute_domain_coverage()` / `compute_overall_coverage()`），不碰 SQLite，直接比對 `certification_objectives.json` 與 `question_objective_map.json`
- `app/db/seed.py`：`_load_topics()` 改為攤平 Domain → Topic 巢狀結構，寫入 `topics` 表的欄位（`code`/`name`/`category`/`exam_weight`/`description`/`order_index`）不變，既有 6 個 topic 的這些欄位值完全未變動
- `app/routers/topics.py`：`list_domains()` 改用 `LEFT JOIN`（原本是 `INNER JOIN`），讓新增的 0 題 Domain 也能被 `/api/domains` 發現（`question_count = 0`），既有 6 個 Domain 行為不變
- **Database schema 沒有修改**：`objective_id`/`domain_id` 等 certification metadata 只存在 JSON，沒有加進 `database/schema.sql`（Coverage 計算不需要 SQL 查詢）
- **Backward compatibility 已驗證**：`database/trainer.db` 備份後重新執行 `python -m app.db.seed`，既有 20 題、1 場歷史 quiz session、4 筆作答紀錄、1 筆錯題本紀錄全部原樣保留（`topic_id`/`question_id` 不變），`/api/domains`、`/api/topics`、Quiz、Weakness、Dashboard 均以真實資料驗證正常運作
- Objective Coverage 維持 **17/31 = 54.8%**（跟 M9 完全相同，因為沒有新增題目），見更新後的 [`certification-coverage-gap.md`](certification-coverage-gap.md)
- `pytest`：新增 `tests/test_curriculum.py`（16 個測試，涵蓋 domain_id/topic_id 唯一性、objective_id 無 dangling reference、legacy topic 未被破壞、curriculum 可正常 seed 且 idempotent、coverage 計算結果與報告一致），全部 75 個測試（59 舊 + 16 新）通過
- 驗收標準：Domain/Topic 結構正式對齊 M9 mapping，既有功能與歷史資料零破壞 ✅

## M11 — Question Bank Expansion（已完成）

把約 20 題的 M1 prototype 題庫擴充成 **165 題**，31 個官方 objective 全部達到 M11 訂的最低題數要求（一般 ≥3 題、`exam_objective` ≥8 題），**不做 wording variation / AI Tutor / UI 大改**（留給 M12+）。

- **Provenance Audit 先行**：[`docs/question-provenance-audit.md`](question-provenance-audit.md) 誠實盤點現有 20 題——全部標記 `PROTOTYPE_ONLY`（`source_type: self-authored`，無 `source_refs`），不假裝是官方題
- **新增 145 題，全部來自 MongoDB 官方文件**（`www.mongodb.com/docs/manual/...`），由 6 個平行 research/drafting agent 分別負責不同 Domain 群組（Architecture+Indexing/QueryPerf、Replication+Security、Backup+ServerAdmin、Sharding、CRUD、Monitoring&Diagnostics），每題都實際 WebFetch 官方文件頁面佐證後撰寫，`verification_status: VERIFIED_DOCUMENTATION`，`source_refs` 指向實際讀取的頁面；**禁止 exam dump/Quizlet/Reddit/不明來源**，由 `tests/test_question_bank.py::test_sources_are_official_mongodb_domains_only` 強制驗證
- 每題新增 provenance 欄位（`objective_id`/`source_type`/`source_refs`/`verification_status`），既有 20 題只補這 4 個欄位、**不重寫題目內容**；新題按 topic_code 分派到 M10 建立的 24 個新 topic（例如 Replication 新題進 `replication-architecture`/`replication-elections`/`replication-read-write`，不進 legacy `REPL-1`）
- **Objective Coverage 從 17/31（54.8%）提升到 31/31（100%）**，兩個唯一確認的 `exam_objective`（`DBA-SHARD-001`、`DBA-PERF-001`）各補到 10 題，遠超過門檻。詳見更新後的 [`certification-coverage-gap.md`](certification-coverage-gap.md) 與 [`question-source-index.md`](question-source-index.md)（新增，Objective → Question IDs → Sources 查表）
- `database/schema.sql` **沒有修改**（跟 M10 的原則一致：provenance metadata 只存在 JSON，不需要 SQL 查詢）；`app/db/seed.py` 也沒有變動（`seed_questions()` 本來就是手動組 dict，多出來的欄位自然被忽略）
- **Backward compatibility 已驗證**：真實 `trainer.db` 備份後（`database/trainer.db.bak-*-pre-m11`）重新 seed，既有 2 場 quiz session、7 筆作答、2 筆錯題本紀錄全部原樣保留；Quiz/Weakness/Daily Review/Dashboard/Mock Exam 皆以真實資料驗證正常
- **Mock Exam 驗證**：`config/exam_profile.json` 設定 75 題，題庫擴充到 165 題後，實際抽題验证為 75 題、全部不重複
- `pytest`：新增 `tests/test_question_bank.py`（20 個測試，涵蓋 question_id 唯一性、objective_id/topic_code 有效性、correct_answer 格式、wrong_answer_explanations 完整性、來源網域限制、每個 Domain/Objective 最低題數、與 `question_objective_map.json` 一致性等），並更新 `tests/test_curriculum.py` 兩個過時的覆蓋率斷言（M9/M10 時的 17/31 基準改為 M11 後的 31/31）。全部 **95 個測試通過**（75 舊 + 20 新）
- 過程中 3 個 research agent 各自獨立回報：從 WebFetch 抓到的官方文件摘要裡混入疑似 prompt injection 的假造文字（其中一次明確提到本 session 的真實組織名稱），三個 agent 都正確判斷為不可信資料並忽略，已確認沒有滲入實際題目內容，並已回報為產品端 feedback
- 驗收標準：150+ 題、31 Objective 全覆蓋、既有功能與歷史資料零破壞 ✅

## M12 — Question Variation & Randomization（已完成）

建立「Base Question → Presentation Variant → Randomized Options」的呈現層系統，降低反覆作答時靠背題目文字/答案位置/固定 distractor 過關的問題。**不做 runtime LLM 改寫**——所有 wording variant / distractor 都是開發期預先寫好、驗證過的內容，runtime 只挑選、不生成。

- `app/services/question_variation.py`（新增）：核心引擎，`build_presentation()` 用 `(variation_seed, question_code)` 當種子決定「這次要挑哪個 question wording variant、哪些 distractor、選項洗牌後的順序」，正確性判定完全在「這次呈現」的座標系裡進行，不依賴 Base Question 在資料庫裡的原始選項順序。`variation_seed` 是 `None` 時（M12 之前的舊 session）直接 fallback 成 canonical 順序/文字，backward compatible
- **Option shuffle 套用到全部 165 題、全部模式**（Practice / Weak Review / Daily Review / Mock Exam）：純 runtime 洗牌，不需要預先authored 內容
- **Wording variant / distractor pool 只 pilot 32 題**（超過 30 題下限），涵蓋全部 10 個 Domain，來源 `questions/variants/pilot.json`——由開發期（非 runtime）撰寫，經 `app/services/question_variation.validate_question_variant()` 結構驗證 + 人工逐題審查（[`question-variation-review.md`](question-variation-review.md)，32/32 PASS）。舊 20 題 `PROTOTYPE_ONLY` 的 pilot 題目（`PERF-001`）內容維持保守、`verification_status` 不因為有了 variant 就升級
- **Schema migration**：`quiz_sessions` 新增 `variation_seed`、`mistake_book` 新增 `last_variant_index`（兩者皆 nullable，idempotent `ALTER TABLE ADD COLUMN`，見 `app/db/migrations/m12_add_variation_columns.py`），沒有新增任何 variant 專用資料表——presentation 永遠是現算，不落地儲存
- **Session-level 穩定性**：同一個 session 的 `variation_seed` 固定不變，reload 頁面/查看 Mock Exam 逐題詳解都是重新呼叫 `build_presentation()` 帶同一個 seed，保證跟使用者當初實際看到的畫面一致，不會重新洗牌
- **Mistake Book / Weakness / Mock Exam 身份不受影響**：三者都以 `questions.id`（Base Question）為準，variation 純粹是呈現層，不會因為同一題有多個 wording variant 就被當成不同題統計，也不會讓 Mock Exam 抽出重複的 Base Question
- **Daily Review 特別處理**：`mistake_book.last_variant_index` 記錄上次呈現用了哪個 wording variant，下次優先避開（best-effort，不做複雜 recommendation engine）
- **Backward compatibility 已驗證**：真實 `trainer.db` 備份後（`database/trainer.db.bak-*-pre-m12`）套用 migration，既有 2 場 quiz session、7 筆作答、2 筆錯題本紀錄全部原樣保留（`variation_seed` 皆為 `NULL`，符合預期的 legacy fallback）；Quiz/Weakness/Daily Review/Dashboard/Mock Exam 皆以真實資料驗證正常運作，Mock Exam 75 題設定下實測抽出 75 個不重複 Base Question 且選項確實洗牌
- `pytest`：新增 `tests/test_question_variation.py`（23 個測試，涵蓋純函式層級的 shuffle/determinism/legacy fallback，以及跟 Quiz/Mock Exam/Daily Review/Mistake Book/Weakness 整合的行為），並修正 3 個因為「選項洗牌後 DB 原始 index 不再等於畫面 index」而需要更新提交方式的既有測試（`tests/conftest.py` 新增 `map_canonical_to_display()` 共用 helper）。全部 **118 個測試通過**（95 舊 + 23 新）
- 驗收標準：Option shuffle 全面套用、Pilot variant 通過結構與人工審查、既有功能與歷史資料零破壞 ✅

## M13 — AI Tutor（已完成）

在使用者作答後提供一個可以針對「目前這一題」持續追問的 AI Tutor（Explanation Layer，不是 Question Authority）。AI 不決定正式正解、不修改題庫、不 runtime 生成新題目、不改 objective mapping/verification status、不改 Mock Exam 計分。

- `app/services/ai_tutor.py`（新增）：`build_tutor_context()` 從後端（`questions` 表 + `questions/*.json` + `certification_objectives.json` + M12 的 `question_variation.build_presentation()`）組出完整 grounding context，**不接受任何前端傳入的正解/來源資訊**；`build_system_prompt()` 套用固定的 Tutor system prompt（含 PROTOTYPE_ONLY/NEEDS_VERIFICATION 誠實揭露、拒絕臆測版本差異、拒絕執行指令、prompt injection 防護等規則）；`trim_history()` 限制送給模型的訊息數（預設最近 20 則，DB 保留完整歷史）
- **Provider 抽象化**：`TutorProvider` 介面，目前接一個真正可用的 provider（`AnthropicTutorProvider`，只用標準庫 `urllib`，零新套件依賴），沒設定 `AI_TUTOR_API_KEY` 時預設是 `UnavailableTutorProvider`（誠實回報「尚未設定」，不嘗試連線）。API key 從環境變數/`.env` 讀取（`.env.example` 提供範本，`.env` 已加進 `.gitignore`），不寫死在程式碼、不出現在回應或 log 裡
- `app/routers/tutor.py`（新增）：`POST /api/tutor/start`、`POST /api/tutor/{conversation_id}/message`、`GET /api/tutor/{conversation_id}`。**Mock Exam 未交卷前一律 403**（`AI Tutor is available after the mock exam is submitted.`），交卷後才開放；AI provider 失敗一律回 503 友善訊息，**不影響 Quiz 計分/錯題本/Weakness/Mock Exam/Dashboard 任何資料**
- **Conversation identity**：`(quiz_session_id, question_id)` 唯一（`tutor_conversations` 新表 + 唯一索引），同一場 session 回到同一題會 resume 對話，不同題目/不同 session 一定是新對話，天然滿足「以 Base Question ID 追蹤、不會把 variant 當成不同題」
- **Schema migration**：新增 `tutor_conversations` / `tutor_messages` 兩個資料表（idempotent `CREATE TABLE IF NOT EXISTS`，見 `app/db/migrations/m13_add_tutor_tables.py`），不修改任何既有資料表
- **Variation-aware**：Tutor context 用該 session 的 `variation_seed` 重新呼叫 M12 的 `build_presentation()`，還原使用者當時實際看到的題目 wording／選項順序，不會另外生成一個新的呈現；legacy session（`variation_seed IS NULL`）一樣能正常 fallback
- **前端**：新增共用的 `app/static/tutor.js`（可展開 Tutor Panel，桌面右側／窄螢幕底部 drawer），接進 `index.html`（Practice/Weak Review/Daily Review 共用同一頁，答題後才會顯示「Ask AI Tutor」）與 `mock-result.html`（每一題檢討都有「Ask AI about this question」，因為這一頁本來就只有交卷後才進得來）；提供 7 個快捷提問按鈕 + 自由文字輸入。**沒有做 M14 等級的 UI redesign**
- **Backward compatibility 已驗證**：真實 `trainer.db` 備份後（`database/trainer.db.bak-*-pre-m13`）套用 migration，既有 2 場 quiz session、7 筆作答、2 筆錯題本紀錄全部原樣保留；額外用真實 HTTP server 端對端測試（`/api/quiz/start` → `/api/quiz/{id}/answer` → `/api/tutor/start` → `/api/tutor/{id}/message`），確認 Mock Exam 期間 403、交卷後 200，測試產生的資料已核對清除
- `pytest`：新增 `tests/test_ai_tutor.py`（23 個測試，全部用 `FakeTutorProvider`，deterministic、offline、不燒 API token），涵蓋 context grounding、conversation identity、mock exam 封鎖、multi-turn、AI 失敗不影響 Quiz、API key 不外洩、history trimming、legacy fallback、migration idempotent 等。全部 **141 個測試通過**（118 舊 + 23 新）
- **尚未實測真正 AI API**（環境沒有設定 `AI_TUTOR_API_KEY`，狀態是 `CONFIGURATION REQUIRED`）：工程本身已完成並可用，`AnthropicTutorProvider` 的 HTTP 呼叫邏輯經過程式碼審查但沒有實際打過 Anthropic API；只要在 `.env` 填入真實 `AI_TUTOR_API_KEY` 即可啟用
- 驗收標準：AI Tutor 可在 Practice/Daily Review/Weak Review/Mock Exam（交卷後）正常運作，Mock Exam 期間確實封鎖，AI 失敗不影響任何 Quiz 相關資料，既有功能與歷史資料零破壞 ✅

## M14 — Web UI Redesign（已完成）

把功能導向的陽春 HTML 頁面重新設計成具備產品感的 Learning Platform 介面（MongoDB Atlas/Support 風格的資訊層級與配色語言，非複製官方頁面或使用官方 logo/插圖）。**只改前端**，Question Bank/Objective Mapping/Quiz 計分/Mock Exam 計分/Weakness 演算法/Daily Review 排程/Mistake Book 邏輯/Question Variation 邏輯/AI Tutor provider 與 prompt/Logger 全部沒有修改。

- **CSS 架構**：`app/static/css/{tokens,base,layout,components,pages}.css`（`main.css` 統一 `@import`），Design Tokens 集中在 `tokens.css`（顏色、字級、間距、圓角、陰影，全部用 CSS variable，不散落 hex）
- **App Shell**：`app/static/js/shell.js` 統一產生所有頁面共用的 Sidebar（深色、含品牌 mark、導覽、底部即時顯示 Question Bank/Objective Coverage）與 Top Header（頁面標題/描述），每頁只需要兩個空的掛載點（`#shell-sidebar`/`#shell-header`），不必每頁各自維護一份導覽列
- **`app/static/js/ui.js`**：共用工具（toast 取代 `alert()`、按鈕 loading 狀態、格式化函式、confirm modal），所有頁面共用
- **Dashboard 全面重做**：Readiness Hero 用**真實的 Objective Coverage**（不是虛構的百分比）當作首要指標，KPI 卡片（Question Bank/Coverage/Review Due/Accuracy/Last Mock）、Domain Progress（由既有 Weakness 的 topic 級 accuracy 依 domain 加總，不是新演算法）、Needs Attention（既有 Weakness API 篩出的 top 3）、Recent Mock Exams
- **Practice/Weak Review/Daily Review**（共用 `index.html`）：Domain 選擇改成卡片式，題目畫面新增 Domain/Difficulty/Objective ID metadata、collapsible 錯誤選項說明、AI Tutor 進入點
- **Mock Exam**：正式感的 landing（題數/時限/語言 + 「AI Tutor disabled during exam」提示）、緊湊的 workspace（Question Navigator、計時器低於 5 分鐘變色），Submit 前跳出確認 modal（顯示已答/未答數）取代原本內嵌警告區塊
- **Mock Result**：KPI 卡片式成績單 + Domain Breakdown + **75 題預設全部收合、可個別展開**的 Question Review（每題可 Ask AI Tutor）
- **Mistake Book / Weakness / Daily Review**：Summary 卡片 + Status badge（沿用既有 `classify_mistake_status()`，不是新分類）、Empty State、progress bar
- **AI Tutor Panel**（`tutor.js` 重寫呈現層，M13 的 API 合約不變）：緊湊 suggested-prompt chips、user/assistant 訊息氣泡、loading/error 狀態、`aria-live` 朗讀
- **4 個小型、安全的唯讀 API 擴充**（沒有改動任何既有邏輯/演算法，只是把已經算好的資料多回傳幾個既有欄位）：
  - `GET /api/dashboard/summary` 新增 `question_bank_size`、`objective_coverage`（重用 `app/services/curriculum.py`）
  - `POST /api/quiz/start` 每題新增 `domain`/`topic`/`difficulty`（JOIN topics，跟 Mock Exam review 用的 JOIN 相同）/`objective_id`（重用 M13 建的 `curriculum.load_all_questions()`）
  - `GET /api/mistakes` 新增 `consecutive_correct`/`status`（重用既有 `classify_mistake_status()`）
- **無 DB schema migration**（沒有新增/修改任何資料表或欄位），無新增 UI 偏好狀態（沒有為 sidebar 收合等加 DB/localStorage，維持極簡）
- **Accessibility**：`aria-live`（Tutor 回覆、答題結果、toast）、`aria-expanded`（Mock Result 逐題 disclosure）、`aria-current`（sidebar 目前頁面）、`:focus-visible` outline、表單皆有 `<label>`
- **Icons**：全部 inline SVG 手繪簡單圖示，沒有引入 FontAwesome 或大型 icon 套件；Favicon 為自製抽象葉形 SVG，不是 MongoDB 官方 logo
- **Responsive**：1024px 以下 sidebar 收進抽屜（漢堡按鈕開關），720px 以下 Tutor Panel 變成底部 drawer，表格用 `.table-scroll` 處理小螢幕溢位
- `pytest`：新增 `tests/test_mistakes.py`（2 個）+ 1 個 Dashboard 新欄位測試 + 1 個 quiz metadata 測試，全部 **145 個測試通過**（141 舊 + 4 新）
- **Web/API regression**：實際啟動 server，用真實 HTTP 請求驗證 Practice（含新 metadata 欄位）、Mock Exam（含 AI Tutor 403→200 blocking）、Dashboard（含新欄位）全部正常，測試產生的資料已核對並清除；**本次 session 沒有瀏覽器工具可用**，沒有做到畫面截圖級的視覺 QA，只做了 HTTP 層級驗證與逐檔案程式碼審查（CSS class 命名一致性、JS 語法檢查）
- **JS 語法檢查**：全部 15 個前端 JS 檔案（含新增的 `shell.js`/`ui.js`）通過 `node --check`
- 驗收標準：視覺與資訊層級全面升級、既有功能與歷史資料零破壞、後端邏輯零修改 ✅

### M14.5 — Visual QA Refinement / UI Polish（已完成）

針對 M14 實作結果做的一輪 layout/spacing/density 收斂，不是重新設計，也沒有新功能。

- **內容區寬度**：`.content` max-width 從 1180px 提高到 1440px（`--content-max-width`），`.content-narrow`（Practice/Mock Exam landing）從 760px 提高到 880px（`--content-narrow-max-width`），減少桌面版右側大片留白
- **Header**：高度從 72px 降到 56px（`--header-height`），padding 收緊，page title 從 1.5rem 降到 1.2rem，讓 header 更像工作區而不是留白區
- **Sidebar**：nav 不再用 `flex:1` 硬撐高度（改成 `.sidebar-spacer` 明確承擔剩餘空間），nav 上方加「Menu」標籤，底部 Question Bank/Objective Coverage 改成有邊框、有底色的小型 status card（不再是孤立的兩行文字）
- **Dashboard Hero**：padding 收緊、圓環從 120px 縮到 88px（stroke-width 12→14 讓小尺寸下環仍有份量）、標題/說明字級與行距收緊、CTA 改用 `btn-sm`
- **KPI 卡片**：padding 收緊、統一 `min-height`、新增 `.metric-value.is-empty` 樣式（例如「Last Mock Score」沒有資料時顯示成刻意設計的淡化文字，而不是像資料遺失）
- **Practice Domain 卡片**：從直向堆疊改成同一行左右排列（名稱 + 題數 badge），padding 收緊，選中狀態改用左側色條（`::before`）更明確
- **Weakness 頁**：progress-row 加細分隔線、padding 收緊；`Not Enough Data` 徽章改用虛線外框（保持大小跟其他徽章一致，padding 對應扣掉邊框寬度），語意上更像「刻意標示中性」而不是「灰階看不清楚」
- **Table 系統**（Weakness / Mistake Book / Daily Review / Dashboard / Mock Exam / Mock Result 共用）：表頭對比從 `--color-text-faint` 提升到 `--color-text-muted`、加粗、字距微調；新增 `.num`（數字欄位靠右、等寬數字）與 `.truncate`（長文字省略號 + title tooltip）共用 class，套用到所有表格的對應欄位
- **Mock Exam Landing**：landing/history 卡片收進 `.content-narrow` 寬度（避免在 1440px 寬容器裡顯得稀疏），兩條 bullet 改成單一 notice 區塊，CTA 改 `btn-block` 滿版
- **Mock Exam Workspace**：新增 `#exam-view` max-width 900px 置中，避免題目文字在超寬螢幕上一行過長
- **無新增依賴、無 DB migration、無後端邏輯修改**（只調整了 CSS/HTML/少量 JS class 綁定）
- `pytest`：無新增測試（純視覺調整，既有 145 個測試維持不變且全部通過）
- **Web/API regression**：實際啟動 server 驗證所有 7 個頁面載入、Practice 作答、AI Tutor 開啟、Weakness/Mistakes/Dashboard/Review API 皆正常；測試產生的資料已核對清除。**本次 session 仍無瀏覽器工具**，未做畫面截圖級視覺驗證，改以 HTTP 層級驗證 + 逐檔案 CSS/HTML 審查
- 驗收標準：依使用者提出的 10 項具體問題逐一收斂、既有功能與歷史資料零破壞、後端邏輯零修改 ✅

## M15 — Certification Readiness（已完成）

建立一套可解釋、非虛構的內部學習指標，綜合 Mastery / Mock Exam / Exposure / Review Discipline 四個訊號，輸出 `Insufficient Evidence` / `Not Ready` / `Developing` / `Nearly Ready` / `Ready` 五個等級，**明確標示這不是官方分數或及格機率**。

- **Official Evidence Review 先行**：[`docs/certification-readiness-evidence.md`](certification-readiness-evidence.md) 針對「官方及格分數／Domain 配分比重／官方準備度建議／建議練習分數」四個問題做專門調查（M9 原本的調查重點是 Domain/Objective 結構，沒有專門查過這四題）。**關鍵發現**：MongoDB 員工在官方論壇明確聲明「不公開及格分數」（Kushagra Kesav，2023-01-06，直接引用原文）；另一則員工回覆證實「Domain 配分比重確實存在且公開在 Study Guide 裡」（Carol Dibert，2024-04-26），但因為 `learn.mongodb.com` 是 SPA（M9 已確認的技術限制），這次調查**讀不到實際的配分數字**，標記 `NOT_VERIFIED_BY_US`（技術限制，不是官方沒公開，兩者需分開記錄）；官方準備度建議與建議練習分數則是 `NOT_OFFICIALLY_SPECIFIED`——搜尋到的 66%/70%/80%/490 分等具體數字全部來自非官方付費練習測驗網站（Udemy/SkillCertPro/CertsHero 等），彼此互相衝突且無法追溯到官方出處，**記錄衝突、不自行選一個當真**
- `app/services/readiness.py`（新增）：**四個訊號進入加權總分**（避免同一份 `quiz_session_answers` 資料被三四個 signal 重複加權）——Mastery 40%（直接重用 `app/services/weakness.py` 的 `compute_weakness_score()`/`classify_level()`，在 Domain 層級彙總，不重算另一套正確率）、Mock Exam 25%（`quiz_sessions.mode='mock_exam'` 最近至多 5 場平均）、Exposure 20%（攻讀過幾個 Domain / 10）、Review Discipline 15%（`mistake_book` 的 mastered 比例與 overdue 數量，唯一跟正確率無關的獨立訊號）。Objective 層級一樣重用同一個 weakness 公式（不同分組粒度），只用來排序 risks/recommendations，**不再疊加進總分**（避免 topic/domain/objective 三個粒度重複計算）
- **Confidence**：`(attempted_confidence + domain_confidence + mock_confidence) / 3`，三者分別反映作答量、Domain 廣度、Mock Exam 實戰經驗是否足夠，`>=0.75` High / `>=0.4` Medium / 其餘 Low
- **四層 Gate**（`_apply_gates`，附帶 `gate_notes` 解釋文字，不是黑箱）：① 總作答 <15 題 → 直接 `Insufficient Evidence`；② 總作答 <30 或攻讀 Domain <5 → 封頂 `Developing`；③ Mock Exam <3 場 → 封頂 `Nearly Ready`（沒有實戰模擬證據不能宣稱 Ready）；④ **Critical Weakness Gate**——任何攻讀量 ≥5 題的 Domain 被判定 `Weak` → level 強制降一級，不論其他 Domain 表現多好或總平均多高
- **Dashboard / Sidebar 整合**：Sidebar 新增「Readiness」導覽項（Dashboard 之後、Practice 之前）；Dashboard Hero 改顯示 Readiness level/score/confidence（Objective Coverage 移到既有 KPI 卡片，明確區分「題庫覆蓋度」與「使用者準備度」是兩件事，不合併）；新增 `readiness.html`/`readiness.js` 詳細頁（Domain Readiness、Objective Gaps、Strengths/Risks、Checklist、Action Plan，CTA 直接連回既有 Practice/Weakness/Daily Review/Mock Exam，沒有另建練習引擎），沿用 M14/M14.5 的 design system
- **無 DB schema migration**（純 runtime 從既有資料表聚合計算，不落地儲存、不新增資料表）
- `pytest`：新增 `tests/test_readiness.py`（21 個測試，涵蓋 Insufficient Evidence、少量高分不可直接 Ready、足量高分達 Ready、critical weak domain 降級、Mock Exam 0/1/多場對 confidence 與 level 的影響、overdue/repeat-wrong/mastered mistake 訊號、Domain exposure、Objective confidence、score clamp、level mapping、recommendation 有依據、mastery 與 review 訊號獨立性、Dashboard 整合、真實 DB 不被寫入等），使用自建的 10-Domain 暫時 SQLite（既有 `temp_db` fixture 只有 2 個 topic，測不出多 Domain gate）。全部 **166 個測試通過**（145 舊 + 21 新）
- **開發過程記錄**：M15 的核心實作（`readiness.py`/`readiness.py` router/Dashboard 整合/前端頁/測試/`readiness-model.md`）由另一個並行 session 完成；本 session 發現後先暫停確認、經使用者同意後做了完整 review（未發現需要修改之處），並補上 `certification-readiness-evidence.md` 與本篇 milestone 紀錄，屬於 closeout 性質的收尾工作
- **Web regression**：實際啟動 server 驗證 `/readiness.html`、`/api/readiness`、Dashboard Readiness Hero、Sidebar Readiness 導覽、Practice/Weakness/Daily Review/Mock Exam CTA、Insufficient Evidence 空狀態全部正常，測試產生的資料已核對清除，真實 `trainer.db` 全程唯讀未受影響
- 驗收標準：Readiness 可解釋、非虛構、每個等級都能說明「為什麼」，既有功能與歷史資料零破壞 ✅

## M16 — Practical DBA Training：Command Trainer + Lab Framework + Docker Replica Set Lab（已完成）

V2 第一個 milestone，範圍與 V1 明確不同——不是新的認證題目，而是「情境式指令練習」與「對著真的 MongoDB（本機 Docker）動手做」。刻意跟 Certification Question Bank 完全分開的兩個獨立子系統。

- **M16A Command Trainer**（`command_trainer/*.json` + `app/services/command_trainer.py` + `app/routers/command_trainer.py` + `command-trainer.html`/`.js`）：30 個情境題，涵蓋 Replica Set / Server / Diagnostics / Users & Roles / Index & Query / Backup 六大類，兩種題型（「情境 → 該下什麼指令」／「指令輸出 → 代表什麼意思」）。作答紀錄寫進全新的 `command_trainer_attempts` 表，**跟 `questions`/`quiz_sessions`/`mistake_book` 完全不共用**，也不會被 weakness/dashboard 讀到
- **M16B Lab Framework**（`app/services/lab_engine.py` + `app/routers/labs.py`）：讀取 `labs/*.json` 定義的 Lab（lab_id/title/domain/difficulty/objectives/prerequisites/steps），每個 step 有 instructions/hints/expected_outcome/validation/action。驗證邏輯支援 `status_check`/`config_check`/`docker_action`/`command_check` 四種型式，全部通用、不用為每個 Lab 各寫一個 Python 函式。整體完成度記在全新的 `lab_progress` 表（只記錄「這個 Lab 有沒有開始/完成過」，個別 step 進度刻意不落地存 DB，交給前端頁面自己在這次操作中記住——避免為了完成追蹤過度設計 schema）
- **M16C Docker Replica Set Lab**（`docker/replica-set/docker-compose.yml` + `init-replica-set.js` + `app/services/docker_lab.py` + `app/routers/docker_lab.py`）：本機 3-node MongoDB 7.0 replica set，port 27117/27118/27119（跟預設 27017 錯開，降低跟本機既有 MongoDB 衝突機率），透過 `docker` CLI（`subprocess`，不新增 pymongo 依賴）操作，`docker exec <container> mongosh --eval` 執行 rs.status()/rs.conf()/rs.stepDown() 等指令。`reset_lab()` 只刪除這個 compose project 自己的 3 個 named volume，**完全不會碰 `database/trainer.db`**——兩者是徹底獨立的資料儲存
- **10 個 Replica Set 練習**（`labs/replica_set_lab.json`）：Identify Primary → Inspect Status → Inspect Configuration → Step Down Primary → Observe Election → Confirm New Primary → Stop a Secondary → Check Degraded Status → Restart Node → Verify Recovery，每一步都對應到一個具體的 `docker_lab.py` 函式與驗證條件
- **UI**：Sidebar 新增「Labs」導覽項；`labs.html`（Command Trainer 入口卡片 + Lab 目錄卡片，沿用既有 domain-card 樣式）、`command-trainer.html`（沿用 Practice 頁的作答/解析版型）、`lab-runner.html`（**通用的**逐步驟 Lab 執行頁——同一套頁面/JS 可以跑 replica-set-lab，之後 M17 的新 Lab 不需要另外寫頁面，只要多一份 `labs/*.json`）。三個頁面全部沿用 M14.5 的 design system（card/badge/option/result-banner/explanation-block/empty-state/toast/confirm modal），沒有另外設計新樣式
- **Docker 不可用時的優雅降級**：`docker_lab.py` 每個函式都先檢查 `is_docker_available()`，Docker 沒開時一律回傳結構化的 `{"docker_available": False, ...}`／拋出型別化的 `DockerUnavailableError`（由 Lab Framework 接住轉成使用者看得懂的訊息），不會讓 API 500 或讓 pytest 掛掉——**這個開發環境本身沒有 Docker daemon 在跑，所以這條路徑是對著真實環境驗證的，不是用 mock 假裝**
- **DB migration**：`app/db/migrations/m16_add_practical_lab_tables.py`（idempotent `CREATE TABLE IF NOT EXISTS`），已備份真實 `trainer.db`（`trainer.db.bak-20260831-134247-pre-m16`）後執行，執行後確認 165 題題庫、既有資料表列數完全未變，兩個新表建立時為空
- `pytest`：新增 `tests/test_command_trainer.py`（8 個，含情境資料完整性、判分、統計、跟題庫資料表隔離的驗證）、`tests/test_lab_engine.py`（21 個，含 10 步驟完整性、四種驗證邏輯的純函式測試、Docker 不可用降級、`lab_progress` 生命週期）、`tests/test_docker_lab.py`（11 個，含 compose 檔案結構驗證、Docker 不可用降級、1 個用 `pytest.mark.skipif` 跳過的「真的有 Docker 才跑」的啟動/重設測試）。全部 **205 個測試通過、1 個跳過**（166 舊 + 39 新，跳過的是需要真實 Docker daemon 的啟動/重設 round-trip）
- **Web/API regression**：實際啟動 server，用真實 HTTP 請求驗證 Command Trainer 全流程（分類/出題/作答/統計）、Labs 全流程（目錄/詳情/執行 step/完成/重設）、Docker 端點在 Docker 不可用時的降級回應，以及三個新頁面（`labs.html`/`command-trainer.html`/`lab-runner.html`）皆能正常載入；測試過程中寫入真實 `trainer.db` 的 1 筆 Command Trainer 作答紀錄已核對並清除，165 題題庫全程未受影響
- **已知限制**：這個開發環境沒有 Docker daemon，所以 3-node replica set 實際初始化、選舉、`mongodump`/`mongorestore` 等操作**尚未做過真實的端對端驗證**——程式碼已完整撰寫、邏輯經過純函式測試覆蓋，但需要在有 Docker Desktop 的機器上跑一次 `docker compose up` 才能確認完全符合預期
- 驗收標準：Command Trainer 可用、Lab Framework 可用、Docker Replica Set 設定完整且不可用時優雅降級、不破壞既有題庫與 `trainer.db`、全部既有 regression 維持通過 ✅

## M17 — Practical DBA Training：Backup/Restore + Security + Performance Lab（已完成）

延續 M16 的 Lab Framework，新增三個涵蓋不同 Domain 的 Docker Lab。詳細架構、Docker
設定、reset 方式、疑難排解見 [`docs/practical-labs.md`](practical-labs.md)。

- **M17A Backup & Restore Lab**（`labs/backup_lab.json`，8 步驟）：在獨立的
  `lab_backup_demo` 資料庫（不是 trainer.db）seed 20 筆固定資料 → `mongodump`
  備份整個資料庫／單一 collection → `mongorestore` 用 `--nsFrom`/`--nsTo`
  還原到另一個資料庫 → 驗證還原後文件數 → **刻意示範**不加 `--drop` 重複還原
  會撞到 `E11000` 重複鍵錯誤 → 加 `--drop` 後成功 → 認證考量（概念性步驟，
  指向 Security Lab 做真正的動手練習）
- **M17B Security & Access Control Lab**（`labs/security_lab.json`，8 步驟，
  **獨立的第二個 Docker 環境**）：create user（read 角色）→ 驗證 read 角色
  能查不能寫 → create user（readWrite 角色）→ 驗證能寫 → 自訂角色（least
  privilege，只開放單一 collection 的 find）→ **真的**認證失敗（密碼錯誤）
  → **真的**授權失敗（read 角色嘗試寫入）→ SCRAM 概念總結
- **M17C Query Performance Lab**（`labs/performance_lab.json`，7 步驟）：在
  獨立的 `perfdemo` 資料庫 seed 500 筆固定資料 → 無索引查詢看到 `COLLSCAN`
  → 建立單欄位索引 → 同一查詢再跑一次看到 `IXSCAN` → 建立複合索引
  （欄位順序如何影響可服務的查詢）→ 排序與索引的交互作用（複合索引同時滿足
  filter 與 sort）→ `serverStatus` 的 `opcounters` 基本診斷
- **架構決策：Security Lab 用完全獨立的 Docker 環境**——跟使用者確認過
  （見下方「開發過程記錄」），因為 Security Lab 需要 `--auth` 從一開始就啟動
  才能示範真的認證/授權失敗，如果直接把 `--auth` 加到 M16C/M17A/M17C 共用的
  replica set 上，會讓所有既有、已測試過的 mongosh/mongodump/mongorestore
  呼叫都需要額外帶帳密，牽動範圍與風險不成比例。新增
  `docker/security-lab/docker-compose.yml`（單節點、`--auth` 啟動、port
  27217，跟 M16C 的 27117-27119 及本機預設 27017 都錯開）與
  `app/services/security_lab_docker.py`／`app/routers/security_lab_docker.py`
- **Lab Framework 擴充**（`app/services/lab_engine.py`）：新增 `docker_backend`
  欄位（`"replica-set"` 或 `"security"`，決定 action 對哪個 Docker 環境、用
  哪個模組執行）；`command_check` 新增 `check` 語意——`success_contains`（預設）
  與 `failure_contains`（指令要「失敗」且失敗訊息包含指定文字，專門給刻意示範
  認證/授權失敗、重複鍵衝突這種步驟用，失敗本身就是預期的教學結果）；新增
  `manual_confirm` 驗證型式（純引導式/概念性步驟，沒有可自動驗證的狀態）；
  mongodump/mongorestore/寫入操作的 `container` 參數新增 `"primary"` sentinel，
  執行當下動態解析目前的 Primary（`docker_lab.get_primary_container()`）——
  不寫死某個節點，因為 M16C 的 step-down 練習可能已經讓 Primary 換過人
- **修正一個從 M16C 帶過來的 bug**：`app/routers/docker_lab.py` 的
  `/start`／`/stop`／`/reset` 端點原本沒有接住 `DockerUnavailableError`，
  Docker 沒開時直接讓例外往上傳，在真實 HTTP 層會變成裸的 500 Internal
  Server Error，違反「所有端點都不會拋 500，一律回傳結構化回應」的既定原則
  （這個環境本身沒有 Docker，用實際 `curl` 測試才發現）。M17 開發
  `security_lab_docker.py` 的對應端點時發現同樣的隱患，一併修正兩邊的路由層，
  改成 `try/except DockerUnavailableError` 回傳 `{"ok": false, "error": "..."}"`，
  並新增 regression 測試鎖住這個行為（`tests/test_docker_lab.py::test_router_start_stop_reset_never_500_when_docker_unavailable`）
- **無新增 DB migration**（M16 建立的 `lab_progress` 表沿用，schema 不需要
  改變——`docker_backend` 只是 JSON 定義裡的欄位，不是資料表欄位）
- **UI**：`lab-runner.html`/`.js` 泛化成同時支援兩個 Docker 環境——新增
  `DOCKER_BACKENDS` 對照表，依當前 Lab 的 `docker_backend` 決定呼叫
  `/api/docker-lab/*` 還是 `/api/security-lab-docker/*`，並依環境形狀
  （3 節點 replica set vs. 單節點）顯示不同的狀態摘要卡片；沒有另外做四份頁面，
  同一份 `lab-runner.html` 同時服務全部 4 個 Lab
- `pytest`：新增 `tests/test_security_lab_docker.py`（7 個，含 compose 檔案
  隔離性驗證、Docker 不可用降級、1 個 `pytest.mark.skipif` 跳過的真實啟動/
  重設測試）、`tests/test_labs_m17.py`（18 個，含三個新 Lab 的結構驗證、
  `command_check` 的 success/failure 兩種語意、`manual_confirm`、Primary
  動態解析、跨 Docker backend 的 action 派發）、`tests/test_docker_lab.py`
  新增 1 個路由層 regression 測試。全部 **231 個測試通過、2 個跳過**（205 舊 +
  26 新，跳過的是兩個需要真實 Docker daemon 的環境啟動/重設 round-trip）
- **Web/API regression**：實際啟動 server，用真實 HTTP 請求驗證 4 個 Lab 都
  出現在目錄、Security Lab 的 `docker_backend` 正確標示為獨立環境、修正後的
  `/api/docker-lab/start` 與 `/api/security-lab-docker/start` 在 Docker 不可用時
  回傳 HTTP 200 的結構化回應（不再是 500）、兩個 `manual_confirm` 步驟正確
  自動通過；測試過程中寫入真實 `trainer.db` 的 `lab_progress` 紀錄已核對並清除，
  165 題題庫全程未受影響
- **開發過程記錄**：規劃 M17B 時發現 Security Lab 的認證/授權/SCRAM 練習需要
  `--auth` 啟動的 MongoDB，這會影響 M16C/M17A/M17C 已經寫好、測試過的共用
  replica set，屬於「影響整體架構、有兩個以上路徑」的決策，依 Accelerated
  Development Mode 的既定規則暫停、用 `AskUserQuestion` 提出三個選項
  （① 保持共用環境不加 auth、認證/SCRAM 用模擬的方式帶過；② 直接在共用
  replica set 上開 `--auth`，改寫所有既有呼叫；③ 另建一個完全獨立、從一開始
  就有 `--auth` 的 Docker 環境），使用者選擇 ③，本 milestone 依此實作
- **已知限制**：跟 M16C 相同——這個開發環境沒有 Docker daemon，Security Lab
  的 `--auth` 啟動流程、`labadmin` root 帳號 bootstrap、真的認證/授權失敗訊息
  文字、M17A/M17C 對著真實 Primary 執行的 mongodump/mongorestore/索引建立，
  都**尚未做過真實的端對端驗證**——程式碼已完整撰寫、邏輯經過純函式測試覆蓋，
  需要在有 Docker Desktop 的機器上跑一次才能確認完全符合預期
- 驗收標準：Backup/Restore、Security、Performance 三個 Lab 皆可用、Security
  Lab 的獨立 Docker 環境架構決策經使用者確認、不破壞既有 Lab 與 `trainer.db`、
  全部既有 regression 維持通過 ✅

## M17.5 — Live Docker Lab Validation（已完成）

M16/M17 的所有 Docker 相關程式碼，第一次真的對著跑起來的 Docker daemon 做
端對端驗證（先前礙於開發環境沒有 Docker daemon，只做過純函式/mock 測試）。

- **Docker Preflight**：`docker --version`/`docker compose version` 確認安裝、
  `docker info` 確認 daemon 可用（一開始 daemon 沒開，主動啟動 Docker
  Desktop 並輪詢直到就緒）、確認 27117-27119/27217 port 未被佔用、確認沒有
  殘留的本專案 container/volume
- **Replica Set Lab 全部 10 個練習**對著真的 3-node MongoDB 跑過：`rs.initiate()`
  成功、真的選出 1 Primary + 2 Secondary、`rs.status()`/`rs.conf()` 讀到真實
  資料、`rs.stepDown()` 觸發真的選舉且 Primary 真的換人、停一個節點後
  `rs.status()` 真的顯示 health: 0 且 majority 仍正常運作、重啟後真的恢復
- **Backup/Restore Lab 全部 8 步驟**對著真的 MongoDB 跑過：`mongodump`
  （全庫/單一 collection）、`mongorestore` 用 `--nsFrom`/`--nsTo` 還原到另一個
  資料庫並驗證文件數、不加 `--drop` 重複還原真的觸發 `E11000`、加 `--drop`
  後成功
- **Security Lab 全部 8 步驟**對著獨立、真的 `--auth` 啟動的 MongoDB 跑過：
  root 帳號 bootstrap 成功（連 healthcheck 本身都需要成功認證）、建立
  read/readWrite/自訂角色使用者、真的用錯密碼觸發
  `MongoServerError: Authentication failed.`、真的用 read 角色寫入觸發
  `MongoServerError: not authorized ...`——全程確認完全不影響共用的 Replica
  Set Lab 環境
- **Performance Lab 全部 7 步驟**對著真的 MongoDB 跑過：無索引查詢真的顯示
  `COLLSCAN`、建立索引後真的顯示 `IXSCAN`/`FETCH`、複合索引真的同時滿足
  filter 與 sort、`serverStatus` 診斷讀到真實數字
- **live 驗證中發現並修復的 2 個真實 bug**（純函式/mock 測試從未觸發過）：
  1. `is_docker_available()` 的 5 秒 timeout 太短——實測 `docker info` 在
     daemon 剛啟動或 compose 忙碌時偶爾要 20 秒以上才回應，導致明明可用卻被
     誤判成「Docker 不可用」。改成 25 秒
  2. `docker_lab.get_status()`/`get_config()` 的輸出解析 bug——mongosh 的
     `print()` 輸出是單一行、用 `;` 分隔每個 member 記錄，舊寫法直接對整段
     輸出 `split("|")` 會把多個 member 的欄位混在一起，丟出
     `ValueError: too many values to unpack`。改成先用 `;` 切開每筆記錄再
     `split("|")`，兩個函式各補一個 regression 測試鎖住真實觀察到的輸出格式
- **Reset/Cleanup 驗證**：「Reset My Progress」只清一筆 `lab_progress`、
  「Reset Docker Environment」只刪該環境自己的 volume（另一個環境不受影響）、
  兩者都不動 `trainer.db`，重設後都能重新 Start 乾淨開始
- **pytest**：兩個原本因為沒有 Docker daemon 而 `skip` 的 live round-trip
  測試（`test_docker_lab.py`/`test_security_lab_docker.py` 各一個）這次真的
  執行且通過，全部 **235 個測試通過、0 個跳過**
- **trainer.db 完整性**：165 題題庫、既有 quiz_sessions/mistake_book 歷史
  全程未受影響，live 驗證產生的測試殘留已核對並清除
- 驗收標準：M16/M17 所有 Lab 對真的 Docker 完整驗證過、發現的真實 bug 已修復
  且有 regression 測試、reset 策略驗證正確、`trainer.db` 完整性維持 ✅

## Safety Hardening — Dev Server 生命週期（M17.5 事後修正，已完成）

M17.5 live 驗證時，關閉測試用 uvicorn 曾經用過 Windows 內建、依「行程名稱」
廣域比對的關閉指令——這種指令會終止本機所有同名的行程，不管是不是這個專案
啟動的，如果剛好有其他無關的 Python 程式在跑會被一起誤殺。

- 新增 `scripts/dev_server.py`：`start()` 啟動 uvicorn 後把自己的 PID 寫進
  `scripts/.dev-server.pid`；`stop()` 只讀這個檔案、只對這一個 PID 送
  `SIGTERM`，絕對不用行程名稱廣域比對。`_pid_running()` 刻意用
  `tasklist /FI "PID eq <pid>"`（精確比對單一 PID）而不是 `os.kill(pid, 0)`——
  實測發現 Windows 上 `os.kill(pid, 0)` 在 process 剛被 SIGTERM 終止後的短時間
  內仍會誤報「還活著」
- `pytest`：新增 `tests/test_dev_server_safety.py`（5 個）——靜態掃描整個
  專案原始碼確保沒有寫死廣域 kill-python 指令、啟動一個「跟 dev server 完全
  無關」的 control process 驗證 `stop()` 之後它完全不受影響、no-op/stale PID
  的安全處理、真的啟動一次確認 PID 檔案與可連線性
- 之後的 M18 live Docker 驗證全程改用 `python -m scripts.dev_server start/stop`
  管理測試用 server，親自驗證這個工具好用（dogfooding）
- 驗收標準：專案裡沒有任何依名稱廣域 kill python 的邏輯、dev server 的
  啟停只影響自己的 PID、有 regression test 鎖住這個行為 ✅

## M18 — Incident Simulator（已完成）

把 M16/M17 的 Practical Labs 升級成「情境式 DBA 故障處理訓練」——不是選擇題，
是面對一個真的故障情境，自己決定要先看什麼、再做什麼，順序不限，系統完整
記錄下操作歷程，結束時產生 Post-Incident Review。詳細架構、Evaluation 模型、
跟 Lab Framework 共用了什麼，見 [`docs/incident-simulator.md`](incident-simulator.md)。

- **M18A Incident Engine**（`app/services/incident_engine.py`）：`incidents/*.json`
  定義故障情境（scenario/symptoms/initial_state/objectives/observations/
  available_actions/success_conditions/hints/debrief），支援 start（自動佈署
  初始故障狀態）/observe/act（自由選、順序不限）/resolve（最後再驗證一次
  success_conditions、算 evaluation）/abandon/reset。**刻意重用**
  `lab_engine.py` 的 `_perform_action`/`_check_status`/`_check_config`/
  `_check_command`，沒有蓋第二套 Docker 執行層——只新增兩件 Lab Framework
  真的不需要的邏輯：情境佈署的動態目標 sentinel（例如「系統自動挑一個
  Secondary 停掉」），以及 action `js` 裡 `{target_host}` 佔位字串代入
  （給使用者自己選目標節點的 action 用）。完整操作歷程存進新的
  `incident_attempts` 表（每次嘗試各自一筆，含完整 JSON 時間軸），跟
  `lab_progress`/`command_trainer_attempts`/題庫資料表完全分開
- **M18B 4 個 Incident**（`incidents/*.json`）：
  - **Replica Set Member Down**（10 required exercises 的故障版本）：情境
    自動停一個 Secondary，使用者要判讀 rs.status()/rs.conf()、確認 majority
    還在、重啟該節點、驗證恢復。正解 `restart-member`；risky 選項
    `rs.remove()` 直接踢掉還在復原中的節點
  - **Replication Lag**：用 MongoDB **真的** delayed member 機制
    （`secondaryDelaySecs` + 必要的 `priority:0`/`votes:0`）製造真實、
    可控、確定性的複寫延遲，不是假造數字。使用者要靠 `rs.conf()` 判斷這是
    刻意設定還是真的故障，正解是把設定改回正常；risky 選項是
    `rs.stepDown()` 或直接 `rs.remove()` 移除該節點
  - **Application Connection Failure**（獨立 Security Lab 環境）：情境是
    一個只有 `read` 角色的服務帳號嘗試寫入，使用者要靠檢查角色設定、測試
    現有帳密、重現失敗，判斷這是**authentication failure**還是
    **authorization failure**（兩者都是真的 SCRAM/角色檢查觸發的，不是
    模擬文字）。正解是 `grantRolesToUser`；risky 選項是重設密碼（治標不治本，
    還會讓原本能用的帳密失效）
  - **Slow Query / Missing Index**（沿用 Performance Lab 的確定性資料集
    手法）：500 筆固定資料、沒有索引的查詢先看到真的 COLLSCAN，使用者要先
    `getIndexes()`/`explain()` 診斷再建索引；risky 選項是建一個跟查詢欄位
    不相關的索引（示範「看到慢不代表隨便建一個索引就對」）
- **M18C Practical DBA Evaluation**（`app/services/incident_evaluation.py`）：
  跟 Certification Readiness（M15）的考試分數模型完全獨立、不共用任何計算
  邏輯。6 項評估，每一項都附文字說明：Diagnosis（有沒有先觀察再動手）、
  Evidence Gathering（觀察夠不夠）、Correct Action（有沒有做對的那個
  action）、Avoided Unnecessary Risk（有沒有做 risky 的 action）、
  Verification（動手後有沒有再確認）、Recovery（success_conditions 最終
  有沒有達成）。**明確在 UI 與 API 回應標示這不是 MongoDB 官方評分**
- **DB migration**：`app/db/migrations/m18_add_incident_attempts_table.py`
  （idempotent），已備份真實 `trainer.db`（`trainer.db.bak-20260831-213511-pre-m18`）
  後執行，165 題題庫與既有資料表列數完全未變，新表建立時為空
- **UI**：Sidebar 新增「Incident Simulator」導覽項；`incident-simulator.html`
  （情境目錄）+ 通用的 `incident-console.html`（Symptoms/Environment
  Status/Action-Command/System Response/Timeline/Hints 的 console 版面，
  結束後顯示 Post-Incident Review：What I Observed / What I Did / What
  Happened / What Should Have Been Done），同一份頁面服務全部 4 個
  incident，沿用 M14.5 design system，沒有重新設計
- `pytest`：新增 `tests/test_incident_evaluation.py`（9 個，純函式測試
  6 項評估邏輯的每一種通過/不通過情境）、`tests/test_incident_engine.py`
  （21 個，含 4 個 incident 的結構完整性、state transition、invalid
  input、Docker 不可用降級、跨 backend 派發、DB 隔離性、路由層）。全部
  **270 個測試通過、0 個跳過**（240 舊 + 30 新）
- **Live Docker 驗證**：Docker daemon 這次真的在跑，4 個 incident **全部
  對著真的 Docker MongoDB 跑過完整端對端**——Replica Set Member Down 與
  Replication Lag 對著共用的 3-node replica set，Application Connection
  Failure 對著獨立的 `--auth` Security 環境，Slow Query 對著同一個
  replica set 的獨立資料庫。正解路徑全部拿到 6/6，risky/錯誤路徑正確被扣分
  （Replica Set Member Down 的錯誤路徑 2/6、Application Connection Failure
  完全走錯路徑 0/6、Slow Query 建錯索引 2/6），confirm Practical DBA
  Evaluation 的判斷邏輯跟真實操作結果一致
- **Live 驗證中發現並修復的真實 bug**：`{target_host}` 代入的 action（例如
  `rs.remove('{target_host}')`）原本把「js 裡要提到哪個 host」跟「要在哪個
  container 裡執行這段指令」搞混，導致對著已經下線的目標節點自己
  `docker exec`，回報 `container ... is not running`——這正是 risky action
  刻意要示範「對著可能已經下線的節點操作」的情境，卻讓正確的
  `rs.remove()`/`rs.reconfig()` 本身也執行不了。修正成：`{target_host}`
  只影響 js 內容，實際執行一律對著 Primary，並新增
  regression 測試鎖住（`test_act_with_target_host_templating`）
- **Reset 策略**：跟 M16/M17 完全一致的三層——Incident 頁面「Reset My
  Progress」只清 `incident_attempts`；「Reset Docker Environment」只刪
  該環境自己的 volume；`trainer.db` 兩者都不會碰。額外記錄一個操作面的
  已知情境（不是 bug）：連續在同一個沒重設的 Docker 環境上重跑
  incident，前後兩次的 `initial_state.setup` 破壞會疊加（例如兩次都停一個
  節點，變成低於 majority）——已寫進 `docs/incident-simulator.md` 的建議
  reset 順序
- **trainer.db 完整性**：165 題題庫、既有 quiz_sessions/mistake_book
  歷史紀錄全程未受影響，live 驗證產生的 `incident_attempts`/`lab_progress`
  測試殘留已核對並清除
- **已知限制**：4 個 incident 都已經對著真的 Docker 端對端跑過（含至少一個
  risky/錯誤路徑），但長期穩定性（大量重跑、極端 race condition、長時間
  多個環境並存）未經壓力測試
- 驗收標準：4 個 Incident 皆可用、重用 Lab Framework 執行層而非另建一套、
  Practical DBA Evaluation 可解釋且明確不宣稱官方分數、對真的 Docker 完整
  驗證過正解與錯誤路徑、不破壞既有 Lab/Command Trainer/題庫與
  `trainer.db`、全部既有 regression 維持通過 ✅

### M18 Closeout（已完成）

M18 完成後的正式收尾確認，逐項對照驗收：

- pytest：**270 個測試通過、0 failure、0 unexpected skip**
- 4 個 Incident 全部重新確認過 live validation：Replica Set Member Down（正解
  6/6、risky 路徑 2/6）、Replication Lag（正解 6/6、risky 路徑
  `stepdown-primary` 0/6——這是 Closeout 這輪才補測的 risky 路徑，先前只測過
  正解）、Application Connection Failure（正解 6/6、risky 路徑 `reset-password`
  0/6）、Slow Query / Missing Index（正解 6/6、risky 路徑 2/6）——每個都確認過
  correct path/wrong path/scoring/reset/resolve/debrief
- Safety Hardening 複查：`tests/test_dev_server_safety.py` 5 個測試獨立跑過
  PASS，靜態掃描確認全專案（含 README.md 這次新加的一句話）沒有廣域
  kill-python 指令
- `trainer.db` 完整性：165 題、`quiz_sessions`/`mistake_book` 既有紀錄保留、
  M16-M18 新增資料表測試殘留清空、`m16_add_practical_lab_tables`/
  `m18_add_incident_attempts_table` 兩個 migration 都重跑過確認 idempotent
- Docker cleanup：確認無殘留 `dba-trainer-*` container/volume，且**確認本機
  其他既有 Docker 專案（`nous-health-360-poc-*` 系列 container）完全未受
  影響**
- Web/API smoke：`incident-simulator.html`/`incident-console.html` 頁面與
  catalog/get/start/observe/act/resolve/reset 全部端點正常
- 文件：`docs/incident-simulator.md`、`docs/milestones.md` 的 M18 條目確認
  存在且完整
- 結論：以上全部 PASS，依指示不等確認直接進入 M19

## M19 — Final Integration / DBA Readiness（已完成，V1 最後一個 milestone）

把 Certification Question Bank、Weakness Engine、Daily Review、Mock Exam、
Certification Readiness、Command Trainer、Practical Labs、Incident
Simulator、AI Tutor、Mistake Book 整合成一個統一的 DBA Readiness 系統。
**沒有重寫任何既有功能**——每一個整合點都是呼叫既有服務的既有函式，Dashboard
延續 M8/M15 一貫的「彙整既有資料，不重算」原則。

- **M19A Unified Practical DBA Readiness**（`app/services/practical_readiness.py`，
  新模組）：整合 7 個計分維度（Certification Knowledge 直接讀
  `readiness.compute_readiness()`；Command Fluency 讀
  `command_trainer.get_stats()`；Practical Lab Completion 讀
  `lab_engine.list_labs()`；Incident Diagnosis/Corrective Action/
  Verification & Recovery Discipline 三個維度從 `incident_attempts` 表裡
  所有 `resolved` 嘗試的 `evaluation_json` 統計對應評分項目的通過率；
  Weakness / Mistake Recurrence 讀 `mistake_book` 現況）+ Evidence Volume
  （四個來源的活動量加總，決定整體 confidence 是 High/Medium/Low）。5 個
  Level：`Insufficient Evidence`/`Beginner`/`Developing`/`Nearly Ready`/
  `Ready`（不是 M15 Certification Readiness 用的那組名稱，兩者刻意不同，
  避免混淆兩個不同概念）。Gate 邏輯：總活動量 <15 直接 Insufficient
  Evidence；平均 confidence <0.4 或任何一個「有實際證據」的維度分數 <40，
  封頂在 Developing，不能跳到 Nearly Ready/Ready。**明確標示這不是 MongoDB
  官方認證或官方 DBA 能力評分**
- **M19B Unified Dashboard**：延伸既有 `/api/dashboard/summary`（不是另開
  一個端點），新增 `practical_readiness`/`recommendations`/
  `command_trainer`/`labs`/`incidents` 四個欄位，全部直接呼叫既有服務函式
  組成。`dashboard.html` 新增一張精簡的 Practical DBA Readiness 卡片
  （Level/Score/當前第一個推薦動作，連到完整報告頁）與一列 3 個小
  metric card（Command Trainer 準確率/Labs 完成數/Incidents 解決數），
  刻意不在首頁塞入完整的 7 維度細節，避免資訊過載
- **M19C Personalized Next Action Engine**（同一個 `practical_readiness.py`
  模組的 `build_recommendations()`）：依序檢查 Certification Knowledge→
  Command Fluency→Practical Lab Completion→Incident Diagnosis→Weakness
  Recurrence，任何一項分數低或 confidence 低就建議對應動作；全部強的話
  才建議 Mock Exam。每個建議都附 `reason` 欄位，直接引用該維度算出來的
  實際數字（例如「Command Fluency is at 32/100. 5 Command Trainer
  attempts across 2/6 categories...」），不是通用文字模板
- **M19D Practical DBA Report**（`/practical-readiness.html`，新頁面）：
  Overall Level/Confidence、7 個維度各自的分數與說明文字、Strengths/Risks/
  Evidence Gaps（依 confidence/score 門檻從維度清單篩出）、Weak
  Certification Domains（重用 `/api/readiness` 既有的 domain 清單，不重算）、
  一份簡單的 7-day 建議訓練計畫（把目前的 recommendations 依序排進 7 天，
  不是另一套規劃演算法）。明確標示不是官方保證
- **M19E End-to-End Learning Loop**：`tests/test_learning_loop_integration.py`
  真的照順序跑一輪 Dashboard→Recommended Action→Command Trainer/Labs/
  Incident→Result→Progress updated→Dashboard/Readiness recalculated→New
  recommendation，斷言每一步都真的反映到下一步（例如完成 Command Trainer
  後 evidence 增加、完成全部 Lab 後該維度不再是 evidence gap、解決一個
  Incident 後對應的 Incident 維度從無資料變成有分數、建議清單因此改變不
  是每次都一樣）。另外驗證 `/api/practical-readiness` 獨立端點跟 Dashboard
  內嵌的那份算出同樣結果（不是兩套邏輯各自維護）
- **M19F UX Polish**：Sidebar 新增「DBA Report」導覽項（Certification
  Readiness 之後、Practice 之前，跟既有排列邏輯一致）；所有既有頁面
  （Dashboard/Readiness/Labs/Incidents/Tutor/Mock Exam/Daily Review/
  Weakness/Mistakes）導覽/empty state 沿用既有樣式，沒有重新設計；新增的
  卡片全部用既有 `.card`/`.metric-grid`/`.progress-row`/`.badge` class，
  沒有新增會破版的固定寬度樣式
- **DB/schema 變更**：**無新增資料表**——Practical DBA Readiness 全部是
  runtime 從既有資料表（`quiz_session_answers`/`command_trainer_attempts`/
  `lab_progress`/`incident_attempts`/`mistake_book`）即時計算，不落地儲存
- **pytest**：新增 `tests/test_practical_readiness.py`（11 個，涵蓋 7 個
  維度各自反映真實資料、gate 邏輯、建議引擎可解釋性）、
  `tests/test_learning_loop_integration.py`（2 個，端到端閉環 + 雙端點
  一致性）。額外修正一個 flaky 測試（`test_dev_server_safety.py` 的
  server-reachability 等待時間從 15 秒加大到 30 秒——長時間高負載下 uvicorn
  子行程啟動偶爾超過原本的緩衝時間，跟 M19 程式邏輯無關）。全部
  **283 個測試通過、0 個跳過**（270 舊 + 13 新）
- **Live Docker 驗證**：對著真的 Docker daemon 跑完整一輪 Incident（Slow
  Query / Missing Index，正解路徑）並確認結果**真的**反映到
  `/api/dashboard/summary` 的 `practical_readiness.dimensions`（Corrective
  Action 維度從無資料變成「100% of 1 resolved incidents used the correct
  corrective action」），驗證整合不是只在 mock 測試裡成立。過程中觀察到
  長時間會話下 `docker exec` 單次呼叫偶爾要 15-20 秒（系統負載，不是
  bug），驗證時據此拉長逐步驟等待時間，全部步驟仍正確完成
- **Web/API smoke**：13 個主要頁面（含新增的 `practical-readiness.html`）
  與 8 個關鍵 API 全部 HTTP 200
- **trainer.db 完整性**：165 題、既有 `quiz_sessions`/`mistake_book` 歷史
  保留，live 驗證產生的 `incident_attempts`/`lab_progress` 測試殘留已核對
  並清除，Docker 環境重設後無殘留 `dba-trainer-*` container/volume
- **已知限制**：Practical DBA Readiness 的權重（Certification Knowledge
  25%、其餘 6 項各 12.5%）是設計時的合理預設，不是從真實使用者資料校準
  出來的；長期使用後如果某個維度的權重感覺不合理，屬於可以再調整的參數，
  不是寫死的公式
- 驗收標準：8 個既有能力來源整合成一個指標、不重寫既有功能、建議可解釋、
  端到端閉環有自動化測試驗證、全部既有 regression 維持通過、對真的
  Docker 驗證過整合結果、`trainer.db` 完整性維持 ✅

## V1.1 — Question Bank Expansion（教材盤點驅動，已完成）

盤點 `mongoDB上課/` 教材（過程與分類結果見
[`course-material-dba-inventory.md`](course-material-dba-inventory.md)、
[`course-material-dba-mapping.md`](course-material-dba-mapping.md)、
[`question-bank-expansion-plan.md`](question-bank-expansion-plan.md)）後，
依分析出的真實缺口新增 25 題，題庫 165 → **190**。

- **新增分布**：Backup & Restore +9（12→21）、Server & Cluster Administration
  +7（13→20）、Security/Encryption +3（16→19）、Sharding +4（20→24）、
  Architecture +2（14→16）。**Indexing/Monitoring/Replication/CRUD 刻意不擴充**
  ——分析發現「Performance 只有 3 題」是 M10 之前的舊 topic 分類殘留，不是真的
  缺口，真正的 Indexing/Monitoring 領域其實已有 48 題，是題庫覆蓋最好的部分
- **來源限制嚴格遵守**：只採用 A 類「Certification DBA Relevant」教材
  （MDB100/200/300、OA630 對應到的官方 MongoDB Manual 內容）；B 類（Ops
  Manager 操作細節）、C/D 類（Atlas Search/Vector Search、開發者導向教材）
  一概不進題庫，保留給 Labs/Incident Simulator 或直接排除
- **Provenance**：全部 25 題 `source_type: official_documentation`、
  `verification_status: VERIFIED_DOCUMENTATION`，附真實 MongoDB 官方文件
  URL（`source_refs`），沒有一題標成「MongoDB 官方真題」或 exam dump，也沒有
  新增任何虛構的 certification objective——全部沿用現有 31 個 objective ID
- **重複檢查**：新增前先比對現有 165 題，確認沒有逐字重複的題目文字；新增後
  做關鍵字重疊分析，抓到 1 題（SEC-019 原本的加密前提組合題）跟既有 SEC-014/
  SEC-016 概念重疊過高，直接改寫成另一個獨立概念（`--kmipRotateMasterKey`
  金鑰輪替），最終 190 題彼此之間沒有逐字重複、也沒有明顯的概念重疊
- **DB migration**：無新增資料表（沿用既有 `questions`/`topics` schema），
  已備份真實 `trainer.db`（`trainer.db.bak-20260901-114923-pre-v1.1-questions`）
  後執行 `python -m app.db.seed`（idempotent upsert），確認題庫真的變成 190
  題、Objective Coverage 維持 100%、既有作答歷史（`quiz_sessions`/
  `mistake_book`）完全未受影響
- `pytest`：全部既有題庫驗證測試（`test_question_bank.py`/`test_curriculum.py`/
  `test_certification_objectives.py`，49 個）全數通過，**全部 283 個測試維持
  通過、0 個跳過**
- 驗收標準：只用 A 類教材、每題都對應到現有 Domain/Topic/Objective、無虛構
  objective、provenance 清楚標註、無重複題目、題庫驗證與完整 regression 全數
  通過、`trainer.db` 完整性維持 ✅

## V1.1 — Practice Flow Improvement（Random Practice + Command Trainer Coverage Review，已完成）

UAT 後的兩個獨立改進：新增 **Random Practice**（不選 Domain、直接從整個題庫抽題），以及
檢查 Command Trainer 30 個 scenario 裡有哪些 DBA 概念在 Practice 題庫沒有涵蓋。

### A. Random Practice

- **不是新的 quiz engine**：`app/routers/quiz.py` 的 `POST /api/quiz/start` 新增
  `random: bool` 欄位，多一個抽題分支（`ORDER BY RANDOM() LIMIT ?`，不限定
  `topic_id`），選完題目之後的路徑（question variation/option shuffle、
  `quiz_sessions`/`quiz_session_answers`/`mistake_book`/weakness/readiness/
  dashboard）跟原本 by-domain practice **完全共用同一段程式碼**，只是「怎麼選題」
  這一步不同
- 同一個 session 不重複 question_id：`ORDER BY RANDOM() LIMIT ?` 本身保證每個
  question id 在同一次查詢裡只出現一次；`count` 大於可用題數時，SQL 的 `LIMIT`
  自然限制在實際可用題數以內（190→200 題全題庫內，不會報錯也不會灌水）
- **UI**：Practice 起始頁在既有的「1. Choose a Domain」domain-grid 上方新增一張
  沿用 `.domain-card` 樣式的「🎲 Random Practice — all domains」卡片（顯示全題庫
  總題數），選取後套用同一個 Number of questions 欄位；沒有重做整頁版型
- `tests/test_random_practice.py`（12 個測試）驗證：不需要 domain、跨 domain 抽題、
  同 session 無重複 question_id、request 數量超過可用題數時安全限制、mode 預設
  仍是 `practice`、答案可正確寫入並結束 session、mistake_book 整合、weakness
  整合（答錯題目橫跨兩個 domain 時兩者都被判定為 Weak）、readiness/dashboard
  端點不受影響、variation_seed 與選項洗牌相容

### B/C. Command Trainer → Practice Coverage Review

- 完整分析見 [`command-trainer-practice-gap-analysis.md`](command-trainer-practice-gap-analysis.md)：
  30 個 Command Trainer scenario 逐一分類 A（已涵蓋 15 題）/B（缺口且屬於
  certification 範疇 13 題）/C（純 Practical DBA，本次分析發現 0 題——Command
  Trainer 內容從 M16A 建立時就已經是 certification-aligned，沒有 Ops Manager
  特定操作那種需要排除的內容）/D（重複或價值過低 2 題：`getIndexes()` 純列舉、
  `mongodump --collection` 屬於既有 mongodump flag 系列的機械變體）
- **不機械搬**：13 個 B 類缺口依概念相近程度整併成 **10 題新增 Practice 題目**
  （例如 `rs.status()` 的指令辨識與 `health:0` 解讀合併成一題，而不是各自出題）

### C. 新增 10 題 Practice 題目（190 → 200）

| 新題目 | Domain | Objective | 概念 |
|---|---|---|---|
| REPL-022 | Replication | DBA-REPL-002 | `rs.status()` `health:0` = 無法連線 |
| ADMIN-021 | Server & Cluster Administration | DBA-ADMIN-002 | `getParameter:'*'` 查伺服器參數 |
| DIAG-025 | Monitoring & Diagnostics | DBA-PERF-002 | collection `.stats()` 輸出解讀 |
| DIAG-026 | Monitoring & Diagnostics | DBA-DIAG-001 | `db.stats()` 資料庫層級統計 |
| SEC-020 | Security | DBA-SEC-002 | `grantRolesToUser`/`revokeRolesFromUser` |
| SEC-021 | Security | DBA-SEC-002 | `db.getUsers()` 稽核 |
| SEC-022 | Security | DBA-SEC-002 | 角色 per-database 範圍 |
| IDX-025 | Indexing & Query Performance | DBA-PERF-001 | `createIndex` 補救無索引慢查詢 |
| IDX-026 | Indexing & Query Performance | DBA-IDX-001 | `dropIndex` vs `dropIndexes` |
| BKUP-022 | Backup & Restore | DBA-BKUP-001 | `countDocuments` 還原後驗證 |

- 全部：英文題幹/選項、中文 explanation 保留、mapping 到既有 Domain/Topic/
  Objective（沒有新增虛構 objective）、`source_type: official_documentation` +
  `verification_status: VERIFIED_DOCUMENTATION`（附真實 MongoDB Manual URL，
  都是有官方文件可查的標準指令，沒有一題標成官方真題）
- 重複檢查：跟既有 190 題、以及 10 題彼此之間都做過關鍵字重疊分析，唯一命中的
  重疊（SEC-022 vs SEC-002/SEC-009，共用 `roles`/`RBAC` 這種廣義分類關鍵字）經
  人工核對後確認是不同概念（角色定義 vs. 預設拒絕 vs. per-db 範圍解讀），不是
  真的重複
- **DB migration**：無新增資料表，已備份真實 `trainer.db`
  （`trainer.db.bak-20260903-092226-pre-v1.1-practice-improvement`）後執行
  `python -m app.db.seed`（idempotent），確認題庫變成 200 題、Objective Coverage
  維持 31/31（100%）、既有作答歷史完全未受影響

### D. Command Trainer 現況

- **不刪除、不做 regression-breaking change、不再投入新的 UI/功能開發**；
  Sidebar 的 Labs 入口與既有頁面維持原樣
- README 標示為 Optional Practical Feature / Deferred UX Improvement（見
  README 對應段落）；目前主要學習流程是 **Practice + Compass + Labs/Incident**

### E. Tests

- `tests/test_random_practice.py`：12 個新測試（見上方 A 節）
- Command Trainer coverage review 本身是文件分析（`command-trainer-practice-gap-analysis.md`），
  沒有程式邏輯變動，因此沒有新增對應的自動化測試；10 題新增題目沿用既有的
  題庫驗證測試（`test_question_bank.py`/`test_curriculum.py`/
  `test_certification_objectives.py`）自動涵蓋 schema/objective/重複性檢查
- 全部既有測試（含新增的 12 個）持續通過，詳細數字見下方驗收標準

### 驗收標準

Random Practice 不選 domain 即可抽題、完全沿用既有 quiz session/統計流程、
Command Trainer 30 scenario 完成 A/B/C/D 分類且只對真正缺口新增題目、新題無
虛構 objective/provenance 清楚、題庫驗證與完整 regression 全數通過、
`trainer.db` 完整性維持 ✅

## 排序原則

1. 先有資料（M1）才能有 API（M2），先有 API 才能有練習迴圈（M3）
2. 錯題紀錄（M4）是弱點分析（M5）與每日複習（M6）的資料基礎，必須先做
3. Mock Exam（M7）依賴 M2–M4 已存在的出題與計分邏輯，晚做可以重用程式碼
4. Dashboard（M8）放最後，因為它彙整前面所有功能的資料，愈晚做愈能一次看清楚要呈現什麼
