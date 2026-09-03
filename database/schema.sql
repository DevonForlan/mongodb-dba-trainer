-- MongoDB DBA Certification Trainer — V1 SQLite Schema
-- Single-file database at database/trainer.db, created by app/db/init_db.py (not yet implemented).

PRAGMA foreign_keys = ON;

-- 學習主題（對應 MongoDB Associate DBA 考試大綱分類）
CREATE TABLE topics (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT NOT NULL UNIQUE,              -- 對應 curriculum/*.json 的 topic code，例如 "SEC-1"
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,                     -- 例如 "Security", "High Availability", "Backup & Recovery"
    exam_weight   REAL,                               -- 該分類在正式考試中的權重（%），未知可為 NULL
    description   TEXT,
    order_index   INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 題庫
CREATE TABLE questions (
    id                            INTEGER PRIMARY KEY AUTOINCREMENT,
    question_code                 TEXT NOT NULL UNIQUE,      -- 對應 questions/*.json 的 question_id，例如 "SEC-001"
    topic_id                      INTEGER NOT NULL REFERENCES topics(id),
    question_text                 TEXT NOT NULL,
    question_type                 TEXT NOT NULL DEFAULT 'single',   -- single | multiple
    options_json                  TEXT NOT NULL,                     -- JSON array，例如 ["A. ...", "B. ..."]
    correct_answer_json           TEXT NOT NULL,                     -- JSON array，例如 [0] 或 [0,2]
    explanation                   TEXT,                              -- 正解的中文解析
    wrong_answer_explanations_json TEXT,                             -- JSON object，key 為選項 index（字串），value 為該選項錯誤原因
    keywords_json                  TEXT,                              -- JSON array，例如 ["replica set", "election"]
    difficulty                    TEXT NOT NULL DEFAULT 'medium',    -- easy | medium | hard
    source                        TEXT,                              -- 例如 "official-study-guide" | "self-authored"
    is_active                     INTEGER NOT NULL DEFAULT 1,
    created_at                    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at                    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 一次練習/複習/模擬考的作答場次
CREATE TABLE quiz_sessions (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    mode                 TEXT NOT NULL,                    -- practice | daily_review | mock_exam
    topic_id             INTEGER REFERENCES topics(id),     -- NULL 代表混合全部主題
    started_at           TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at          TEXT,
    total_questions      INTEGER NOT NULL DEFAULT 0,
    correct_count        INTEGER NOT NULL DEFAULT 0,
    score_percent        REAL,
    time_limit_seconds   INTEGER,                           -- 只有 mock_exam 會用到；配合 started_at 算出 server 端權威 deadline
    variation_seed       INTEGER                            -- M12：這場 session 的 Presentation Variation 種子。NULL = 舊 session（M12 之前），呈現時 fallback 成 canonical 順序/文字，不重新洗牌
);

-- 每一題的作答紀錄（Quiz 練習 + Mock Exam 共用）
CREATE TABLE quiz_session_answers (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id            INTEGER NOT NULL REFERENCES quiz_sessions(id),
    question_id           INTEGER NOT NULL REFERENCES questions(id),
    selected_answer_json   TEXT NOT NULL,               -- JSON array，使用者選擇的選項 index
    is_correct             INTEGER NOT NULL,             -- 0 | 1
    time_spent_seconds     INTEGER,
    answered_at            TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 同一場 session 對同一題只保留最新一次作答（Mock Exam 允許修改答案 / 上一題下一題導覽）
CREATE UNIQUE INDEX idx_quiz_session_answers_session_question
    ON quiz_session_answers(session_id, question_id);

-- 錯題本：每題最多一列，記錄錯誤次數與下次複習排程
CREATE TABLE mistake_book (
    question_id        INTEGER PRIMARY KEY REFERENCES questions(id),
    wrong_count         INTEGER NOT NULL DEFAULT 0,
    first_wrong_at      TEXT,
    last_wrong_at       TEXT,
    mastered            INTEGER NOT NULL DEFAULT 0,      -- 0 | 1，答錯即歸零；連續答對達門檻或使用者手動標記時設為 1
    last_reviewed_at    TEXT,
    next_review_due     TEXT,                             -- ISO date，供「每日複習」排程使用（app/services/review_schedule.py）
    consecutive_correct INTEGER NOT NULL DEFAULT 0,        -- Daily Review 中連續答對次數；答錯歸零，決定下次複習間隔與是否 Mastered
    last_variant_index  INTEGER                            -- M12：Daily Review 上次呈現這一題時選中的 question wording variant index（0 = base wording），下次優先避開，避免使用者靠背答案位置/wording 過關
);

-- M13 AI Tutor：一次「針對某題」的多輪對話。以 (quiz_session_id, question_id) 唯一，
-- 同一場 session 裡回到同一題會 resume 同一個 conversation，不同題目一定是不同 conversation。
-- 只保存使用者與 AI 的對話內容，不保存 MongoDB 官方文件全文（那些只用 question 的
-- source_refs 引用連結，不落地儲存文件內容）。
CREATE TABLE tutor_conversations (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_session_id    INTEGER NOT NULL REFERENCES quiz_sessions(id),
    question_id        INTEGER NOT NULL REFERENCES questions(id),
    created_at         TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX idx_tutor_conversations_session_question
    ON tutor_conversations(quiz_session_id, question_id);

-- 對話裡的單一訊息（使用者提問 / AI 回覆）。role 是 'user' 或 'assistant'。
CREATE TABLE tutor_messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES tutor_conversations(id),
    role             TEXT NOT NULL,             -- 'user' | 'assistant'
    content          TEXT NOT NULL,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Weakness 分析用的彙總視圖（由 quiz_session_answers 即時計算，不落地儲存）
CREATE VIEW topic_stats AS
SELECT
    t.id                                                    AS topic_id,
    t.name                                                  AS topic_name,
    COUNT(qsa.id)                                            AS total_attempts,
    COALESCE(SUM(qsa.is_correct), 0)                         AS correct_attempts,
    ROUND(1.0 * COALESCE(SUM(qsa.is_correct), 0) / NULLIF(COUNT(qsa.id), 0), 4) AS accuracy_rate
FROM topics t
JOIN questions q ON q.topic_id = t.id
LEFT JOIN quiz_session_answers qsa ON qsa.question_id = q.id
GROUP BY t.id;

-- M16 Practical DBA Training：Command Trainer 與 Lab Framework 刻意跟上面的
-- Certification Question Bank（topics/questions/quiz_sessions/...）完全分開，
-- 不共用資料表、不共用統計邏輯（weakness/dashboard 都不會讀到這兩張表），
-- 避免「練習指令」污染「認證題庫」的進度數據。

-- Command Trainer 的作答紀錄。scenario 內容本身放在 command_trainer/*.json（來源檔），
-- 不進資料庫——這裡只記錄「答過哪一題、對不對、何時」，供簡單的進度統計使用。
CREATE TABLE command_trainer_attempts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    scenario_id   TEXT NOT NULL,          -- 對應 command_trainer/*.json 的 scenario_id
    category      TEXT NOT NULL,
    is_correct    INTEGER NOT NULL,       -- 0 | 1
    answered_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Lab Framework 的完成狀態。lab 定義本身放在 labs/*.json（來源檔），不進資料庫；
-- 這裡只記錄每個 lab 目前的狀態，一個 lab_id 最多一筆（reset 時清成 not_started）。
-- 刻意不做多次嘗試歷史記錄的正規化表格——這是單人本機工具，不需要。
CREATE TABLE lab_progress (
    lab_id           TEXT PRIMARY KEY,     -- 對應 labs/*.json 的 lab_id
    status           TEXT NOT NULL DEFAULT 'not_started',  -- not_started | in_progress | completed
    attempt_count    INTEGER NOT NULL DEFAULT 0,
    last_attempt_at  TEXT,
    completed_at     TEXT
);

-- M18 Incident Simulator 的作答歷程。incident 定義本身放在 incidents/*.json
-- （來源檔），不進資料庫。跟 lab_progress 不同的地方：Incident 是「投查式」而
-- 不是固定步驟，同一次嘗試裡使用者做了哪些 observation/action、順序為何，
-- 是 Post-Incident Review 一定要能重現的資訊，所以每次嘗試各自一筆（不是像
-- lab_progress 那樣一個 id 只保留一筆現況），完整時間軸存成 JSON——刻意不拆成
-- 正規化的 incident_events 表，這是單人本機工具，不需要那種查詢彈性。
CREATE TABLE incident_attempts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id      TEXT NOT NULL,        -- 對應 incidents/*.json 的 incident_id
    status           TEXT NOT NULL DEFAULT 'in_progress',  -- in_progress | resolved | abandoned
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at      TEXT,
    timeline_json    TEXT NOT NULL DEFAULT '[]',   -- JSON array：每筆 observe/act 紀錄
    evaluation_json  TEXT                          -- 結束時才寫入的 Practical DBA Evaluation 結果
);
