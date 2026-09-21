-- MongoDB DBA Certification Trainer — V1 SQLite Schema
-- Single-file database at database/trainer.db, created by app/db/init_db.py (not yet implemented).

PRAGMA foreign_keys = ON;

-- Learning topics (correspond to MongoDB Associate DBA exam syllabus categories)
CREATE TABLE topics (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT NOT NULL UNIQUE,              -- corresponds to the topic code in curriculum/*.json, e.g. "SEC-1"
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,                     -- e.g. "Security", "High Availability", "Backup & Recovery"
    exam_weight   REAL,                               -- this category's weight (%) on the real exam; may be NULL if unknown
    description   TEXT,
    order_index   INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Question bank
CREATE TABLE questions (
    id                            INTEGER PRIMARY KEY AUTOINCREMENT,
    question_code                 TEXT NOT NULL UNIQUE,      -- corresponds to the question_id in questions/*.json, e.g. "SEC-001"
    topic_id                      INTEGER NOT NULL REFERENCES topics(id),
    question_text                 TEXT NOT NULL,
    question_type                 TEXT NOT NULL DEFAULT 'single',   -- single | multiple
    options_json                  TEXT NOT NULL,                     -- JSON array, e.g. ["A. ...", "B. ..."]
    correct_answer_json           TEXT NOT NULL,                     -- JSON array, e.g. [0] or [0,2]
    explanation                   TEXT,                              -- explanation of the correct answer
    wrong_answer_explanations_json TEXT,                             -- JSON object; key is the option index (as a string), value is why that option is wrong
    keywords_json                  TEXT,                              -- JSON array, e.g. ["replica set", "election"]
    difficulty                    TEXT NOT NULL DEFAULT 'medium',    -- easy | medium | hard
    source                        TEXT,                              -- e.g. "official-study-guide" | "self-authored"
    is_active                     INTEGER NOT NULL DEFAULT 1,
    created_at                    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at                    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- One practice/review/mock-exam answering session
CREATE TABLE quiz_sessions (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    mode                 TEXT NOT NULL,                    -- practice | daily_review | mock_exam
    topic_id             INTEGER REFERENCES topics(id),     -- NULL means all topics mixed together
    started_at           TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at          TEXT,
    total_questions      INTEGER NOT NULL DEFAULT 0,
    correct_count        INTEGER NOT NULL DEFAULT 0,
    score_percent        REAL,
    time_limit_seconds   INTEGER,                           -- only used by mock_exam; combined with started_at to compute the server-side authoritative deadline
    variation_seed       INTEGER                            -- M12: this session's Presentation Variation seed. NULL = a legacy session (pre-M12); falls back to canonical order/text when presenting, no reshuffling
);

-- Per-question answer records (shared by Quiz practice + Mock Exam)
CREATE TABLE quiz_session_answers (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id            INTEGER NOT NULL REFERENCES quiz_sessions(id),
    question_id           INTEGER NOT NULL REFERENCES questions(id),
    selected_answer_json   TEXT NOT NULL,               -- JSON array, the option index/indices the user selected
    is_correct             INTEGER NOT NULL,             -- 0 | 1
    time_spent_seconds     INTEGER,
    answered_at            TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Only the latest answer is kept for the same question within one session (Mock Exam allows changing an answer / prev-next navigation)
CREATE UNIQUE INDEX idx_quiz_session_answers_session_question
    ON quiz_session_answers(session_id, question_id);

-- Mistake book: at most one row per question, tracking wrong-answer count and the next review schedule
CREATE TABLE mistake_book (
    question_id        INTEGER PRIMARY KEY REFERENCES questions(id),
    wrong_count         INTEGER NOT NULL DEFAULT 0,
    first_wrong_at      TEXT,
    last_wrong_at       TEXT,
    mastered            INTEGER NOT NULL DEFAULT 0,      -- 0 | 1; resets to 0 on a wrong answer; set to 1 once consecutive correct answers reach the threshold or the user manually marks it
    last_reviewed_at    TEXT,
    next_review_due     TEXT,                             -- ISO date, used by the "Daily Review" scheduler (app/services/review_schedule.py)
    consecutive_correct INTEGER NOT NULL DEFAULT 0,        -- consecutive correct answers within Daily Review; resets on a wrong answer; determines the next review interval and whether it's Mastered
    last_variant_index  INTEGER                            -- M12: the question wording variant index (0 = base wording) shown last time this question appeared in Daily Review; avoided next time first, so the user can't pass by memorizing the answer position/wording
);

-- M13 AI Tutor: a multi-turn conversation "about a specific question". Unique on
-- (quiz_session_id, question_id) — returning to the same question within the same
-- session resumes the same conversation, and different questions are always
-- different conversations. Only stores the conversation content between the user
-- and the AI; never stores the full text of official MongoDB documentation (that
-- only uses the question's source_refs links, never storing the document content itself).
CREATE TABLE tutor_conversations (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_session_id    INTEGER NOT NULL REFERENCES quiz_sessions(id),
    question_id        INTEGER NOT NULL REFERENCES questions(id),
    created_at         TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX idx_tutor_conversations_session_question
    ON tutor_conversations(quiz_session_id, question_id);

-- A single message within a conversation (a user question / an AI reply). role is 'user' or 'assistant'.
CREATE TABLE tutor_messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES tutor_conversations(id),
    role             TEXT NOT NULL,             -- 'user' | 'assistant'
    content          TEXT NOT NULL,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Aggregate view used for Weakness analysis (computed live from quiz_session_answers, never stored)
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

-- M16 Practical DBA Training: the Command Trainer and Lab Framework are
-- deliberately kept completely separate from the Certification Question Bank
-- above (topics/questions/quiz_sessions/...) — no shared tables, no shared stats
-- logic (weakness/dashboard never read these two tables), to prevent "command
-- practice" from polluting the "certification question bank" progress data.

-- Command Trainer answer records. Scenario content itself lives in
-- command_trainer/*.json (the source file) and is never stored in the DB — this
-- only records "which scenario was answered, whether it was correct, and when",
-- for simple progress statistics.
CREATE TABLE command_trainer_attempts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    scenario_id   TEXT NOT NULL,          -- corresponds to the scenario_id in command_trainer/*.json
    category      TEXT NOT NULL,
    is_correct    INTEGER NOT NULL,       -- 0 | 1
    answered_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Lab Framework completion state. Lab definitions themselves live in
-- labs/*.json (the source file) and are never stored in the DB; this only
-- records each lab's current status, at most one row per lab_id (reset clears
-- it back to not_started). Deliberately no normalized table of multi-attempt
-- history — this is a single-user local tool and doesn't need one.
CREATE TABLE lab_progress (
    lab_id           TEXT PRIMARY KEY,     -- corresponds to the lab_id in labs/*.json
    status           TEXT NOT NULL DEFAULT 'not_started',  -- not_started | in_progress | completed
    attempt_count    INTEGER NOT NULL DEFAULT 0,
    last_attempt_at  TEXT,
    completed_at     TEXT
);

-- M18 Incident Simulator attempt history. Incident definitions themselves live
-- in incidents/*.json (the source file) and are never stored in the DB.
-- Different from lab_progress: an Incident is "investigative" rather than a
-- fixed sequence of steps — which observations/actions the user made within one
-- attempt, and in what order, is information the Post-Incident Review must be
-- able to reproduce, so each attempt gets its own row (not just one row per id
-- holding the current state like lab_progress), with the full timeline stored
-- as JSON — deliberately not split into a normalized incident_events table,
-- since this is a single-user local tool that doesn't need that kind of query flexibility.
CREATE TABLE incident_attempts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id      TEXT NOT NULL,        -- corresponds to the incident_id in incidents/*.json
    status           TEXT NOT NULL DEFAULT 'in_progress',  -- in_progress | resolved | abandoned
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at      TEXT,
    timeline_json    TEXT NOT NULL DEFAULT '[]',   -- JSON array: each observe/act record
    evaluation_json  TEXT                          -- the Practical DBA Evaluation result, written only when finished
);
