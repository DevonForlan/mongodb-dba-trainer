# Data Model (V1)

The full SQL definitions live in [`database/schema.sql`](../database/schema.sql). This document explains what each table is for and how they relate.

## Entity relationship overview

```
topics 1───N questions 1───N quiz_session_answers N───1 quiz_sessions
                  │
                  └──1───0/1 mistake_book
```

## Table descriptions

| Table | Purpose | Related feature |
|---|---|---|
| `topics` | Study topics from the MongoDB DBA exam outline (e.g. Security, High Availability, Backup & Recovery) | Topic management |
| `questions` | The question bank itself, including options, correct answers, and explanations | Question bank system |
| `quiz_sessions` | A single attempt session (practice / daily review / mock exam) | Quiz practice, daily review, Mock Exam |
| `quiz_session_answers` | The result of each answered question — the raw data source behind every analytics feature; only the latest answer for a given question within a session is kept | Quiz practice, mistake log, weakness analysis, Mock Exam |
| `mistake_book` | At most one row per question, tracking mistake count, mastery status, and next review date | Mistake log, daily review scheduling |
| `topic_stats` (view) | Per-topic accuracy computed on the fly from `quiz_session_answers`, not persisted, to avoid duplicating data | Weakness analysis, progress dashboard |
| `tutor_conversations` (added in M13) | A single multi-turn AI Tutor conversation "about a given question," uniquely identified by `(quiz_session_id, question_id)` | AI Tutor |
| `tutor_messages` (added in M13) | An individual message within a conversation (`role` is `user` or `assistant`) | AI Tutor |

## Design rationale

- **No separate `progress` or `weakness` tables**: both of these can be derived from `quiz_session_answers` via SQL aggregation (see the `topic_stats` view). In V1 we present them through a view rather than maintaining redundant summary tables. If performance becomes an issue later, we can revisit this as a materialized table plus a scheduled refresh.
- **`mistake_book` uses `question_id` as its primary key**: a question has at most one mistake-tracking row. The `next_review_due` column implements the simplest possible spaced-repetition mechanism — we deliberately skip a full SM-2 algorithm. The scheduling rules (+1 day on a wrong answer; +3/+7/+14/+30 days depending on the streak of correct answers) live in `app/services/review_schedule.py` as pure functions with no database dependency, which makes them easy to test.
- **`mistake_book.consecutive_correct`** (added in M6): tracks the current streak of correct answers during review, reset to zero on any miss. It drives two things — the next review interval, and whether a question is automatically marked Mastered (once the streak reaches 3). There's no separate `review_count` column, because both the scheduling logic and the Mastered determination only need the current streak, not a lifetime review count.
- **`quiz_sessions.time_limit_seconds`** (added in M7, used only when `mode = mock_exam`): at exam start, `time_limit_minutes` from `config/exam_profile.json` is converted to seconds and stored. That way, even if the config file changes later, the time limit for an exam already in progress stays fixed. The deadline is always `started_at + time_limit_seconds`, computed server-side, so a frontend reload can't affect it.
- **Unique index on `quiz_session_answers` for `(session_id, question_id)`** (added in M7): Mock Exam needs to let the user navigate back and forth with Previous/Next and change answers before submitting. With a unique index plus `INSERT ... ON CONFLICT DO UPDATE`, only the latest answer to a given question is kept — repeated edits don't create multiple rows for the same question in `quiz_session_answers` (which would otherwise skew stats like "number correct"). This index doesn't affect practice / weak_review / daily_review, since those modes' existing UI never lets you go back and change an answer to begin with.
- **`options_json` / `correct_answer_json` / `selected_answer_json` are stored as JSON strings**: the number of options isn't fixed, and a question can be single- or multi-select, so a JSON array is simpler than a separate normalized `question_options` table — consistent with V1's principle of avoiding unnecessary complexity.
- **`quiz_sessions.topic_id` is nullable**: this represents a mixed all-topics practice session or a mock exam, without forcing the semantics of a single topic.
- **`questions.question_code`**: corresponds to the `question_id` in the source question-bank JSON (e.g. `"SEC-001"`), for human identification and cross-file traceability. Internally, the DB still uses `id` (INTEGER) as the primary key / foreign key.
- **`questions.wrong_answer_explanations_json`**: a JSON object keyed by option index (as a string), whose value explains why that particular option is wrong. It's shown alongside `explanation` after answering, so the user understands every option, not just the correct one.
- **`questions.keywords_json`**: a JSON array of keywords relevant to the question (e.g. `["replica set", "election"]`). In V1 this is stored but not yet used for search.
- **Domain vs. Topic mapping**: the "select a Domain" control in the UI maps to `topics.category` (e.g. Architecture, Replication, Security, Indexing, Backup, Performance), while `topics.name` is the finer-grained topic name within that domain. Given V1's small data volume, we currently keep one topic per domain; more topics can be added under the same category later without any schema change.

## AI Tutor (since M13)

`tutor_conversations` / `tutor_messages` are the two tables added in M13 (via idempotent `CREATE TABLE IF NOT EXISTS` statements, see `app/db/migrations/m13_add_tutor_tables.py`). They only store the conversation content between the user and the AI — never the full text of MongoDB's official documentation. `source_refs` are reference links only; the AI Tutor never fetches the actual content behind those links at runtime (see below).

- **Conversation identity: unique on `(quiz_session_id, question_id)`**: returning to the same question within the same session resumes the same conversation (enforced by the `idx_tutor_conversations_session_question` unique index). Answering the same question in a different session, or a different question in the same session, always starts a new conversation. This is a deliberate choice to avoid grounding contradictions that could arise if the answer/presentation for the "same" question differed across sessions.
- **Grounding is assembled entirely server-side** (`app/services/ai_tutor.build_tutor_context()`), and never accepts a correct_answer / source_refs / verification_status supplied by the frontend: the correct answer and explanation come from the `questions` table; `objective_id`/`source_type`/`source_refs`/`verification_status` come from `questions/*.json` (via `app/services/curriculum.load_all_questions()`); `domain`/`topic`/`certification_relevance` come from `certification_objectives.json`; and `app/services/question_variation.build_presentation()` is called with that session's `variation_seed` to reconstruct exactly the wording/option order the user actually saw (a legacy session with `variation_seed IS NULL` still falls back correctly to the canonical presentation, consistent with the M12 logic).
- **The AI never overwrites the official answer**: Tutor replies are only stored in `tutor_messages`; the correct answer/explanation in `questions` is never affected by the conversation.
- **No runtime fetching of external documents**: `source_refs` are shown purely as reference links; their content is never fetched and injected into the prompt during a conversation. This is a deliberate design decision to sidestep the "WebFetch possibly encountering prompt injection" risk observed during the M11 research phase — the Tutor simply never fetches any web page.
- **Provider abstraction**: `app/services/ai_tutor.py` defines a `TutorProvider` interface. Currently there is one real, working provider (`AnthropicTutorProvider`, which uses only the standard library's `urllib` — no extra dependency needed), plus a `FakeTutorProvider` (for pytest) and an `UnavailableTutorProvider` (the default when `AI_TUTOR_API_KEY` isn't set — it immediately reports "not configured" rather than attempting a connection). The API key is always read from an environment variable (or an optional `.env`, see `.env.example`); it's never hardcoded, and never appears in any API response or log.
- **Blocked during Mock Exam**: `_assert_mock_exam_allows_tutor()` in `app/routers/tutor.py` checks whether the session is `mode = mock_exam` and not yet submitted (`finished_at IS NULL`); if so, it always returns 403, to prevent leaking answers via the Tutor. It becomes available once the exam has been submitted (`finished_at` is not NULL).
- **The message history sent to the model is capped** (`app/services/ai_tutor.trim_history()`, defaulting to the most recent 20 messages). The DB retains the full history — this cap just prevents sending the entire conversation history to the model every turn and letting token usage grow without bound.

## Question Presentation Variation (since M12)

`quiz_sessions` gained a nullable `variation_seed INTEGER` column, and `mistake_book` gained a nullable `last_variant_index INTEGER` column, both via idempotent `ALTER TABLE ADD COLUMN` statements (see `app/db/migrations/m12_add_variation_columns.py`), leaving existing rows unaffected.

- **`quiz_sessions.variation_seed`**: a random integer generated when the session is created. For every question in that session, which wording variant is used, what order the shuffled options appear in, and (for pilot questions) which distractors are chosen — all of this is computed **on the fly** using `(variation_seed, question_code)` as the seed, via `app/services/question_variation.build_presentation()`. Nothing precomputed is stored. The benefit: reloading the page, or viewing the per-question breakdown after a Mock Exam is submitted, both just call the same function with the same `variation_seed` and get back exactly the same presentation — no need for a separate `presentation_json` column or a variant-association table.
- **`variation_seed IS NULL`**: represents a legacy session created before M12 (or any session that never went through the new flow). When `build_presentation()` receives `variation_seed=None`, it returns the base question's original content and original option order, matching pre-M12 behavior exactly — a deliberate backward-compatibility fallback that requires no migration of old data.
- **`mistake_book.last_variant_index`**: read and written only by Daily Review (`mode == "daily_review"`). It records which question-wording variant index was shown last time (0 = base wording), so the next presentation of the same question tries to avoid repeating it, reducing the chance a user passes by memorizing wording rather than understanding the material. This is the only variation-related state that needs to persist across sessions — shuffled order and distractor selection don't need persistence, since they can be recomputed on demand from `(variation_seed, question_code)`.
- **Correctness checking never relies on the options' original (canonical) order in the database**: `submit_answer()` in `app/routers/quiz.py` always recomputes "what the user actually saw" using that session's `variation_seed`, and compares against the position of the correct answer within that presentation's coordinate system — not the original index in `questions.correct_answer_json`. See [`question-variation-review.md`](question-variation-review.md) and the module docstring in `app/services/question_variation.py` for details.
- **Wording variants / distractor pools live only in JSON** (`questions/variants/pilot.json`), never in SQLite — for the same reason as the M10/M11 certification metadata: this content only needs to be hand-authored during development and picked at runtime; it never needs to be queried via SQL, so putting it in the database would just add complexity for no benefit.

## Curriculum JSON structure (since M10)

The `topics` table schema in `database/schema.sql` was **unchanged** in M10 (it's still just `code`/`name`/`category`/`exam_weight`/`description`/`order_index`), but its source file `curriculum/topics.json` changed from "a flat array of 6 topics" to a "Domain → Topic" nested structure, in order to carry the Official Objective Mapping introduced in M9:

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

- `domain_id`, `objective_ids`, `certification_relevance`, and `legacy` are certification metadata that **exists only in JSON and is never written to SQLite**. `_load_topics()` in `app/db/seed.py` flattens the nested structure and writes only six fields into the `topics` table: `topic_id → code`, `topic → name`, `category`, `exam_weight`, `description`, `order_index`. The remaining fields are used only by `app/services/curriculum.py` for validation and coverage calculations. These fields aren't added to the database because coverage calculation only needs to cross-reference two JSON files (`certification_objectives.json` and `question_objective_map.json`) — it doesn't need SQL querying, in keeping with CLAUDE.md's principle of not rewriting the whole database for the sake of theoretical completeness.
- The 6 topics marked `legacy: true` (`ARCH-1`/`REPL-1`/`SEC-1`/`IDX-1`/`BKUP-1`/`PERF-1`) are the topics that existed from M0–M8 and currently hold actual questions and answer history; their `code`/`name`/`category`/`order_index` are completely unchanged. Their `objective_ids` were **reverse-derived from `curriculum/question_objective_map.json`** — the union of whichever objective_ids the existing questions under that topic actually map to — rather than assigned arbitrarily. For example, `PERF-1`'s `objective_ids` include `DBA-IDX-002` because the existing question `PERF-002` was judged in M9 as a Medium-confidence match to `DBA-IDX-002` (see `question-objective-gap.md`).
- The 24 topics marked `legacy: false` are new placeholders added in M10 for official categories that currently have 0 questions. Their `topic_id` uses readable kebab-case (e.g. `sharding-fundamentals`), and shares the same string as `code` (the `topics.code` column). A single Domain can have both 1 legacy topic and several new topics coexisting (e.g. the Replication domain has `REPL-1` (legacy) alongside `replication-architecture`/`replication-elections`/`replication-read-write` (new)) — this is intentional; see the "M10 Execution Results" section of [`curriculum-migration-plan.md`](curriculum-migration-plan.md) for the rationale.
- Because the same objective_id can be referenced by both a legacy topic and a new topic (see the example above), coverage calculation in `app/services/curriculum.py` deliberately does **not** look things up via `topics.json`'s `objective_ids`. Instead it directly cross-references `certification_objectives.json` (the 31 official objectives, each with its `domain`) against `question_objective_map.json` (the question-to-objective_id mapping), avoiding double-counting or under-counting coverage due to overlapping topic ownership of the same question.

## Relationship between the question source files (`questions/` directory) and the database

The `questions/` directory holds the human-readable, version-controlled question-bank source files (JSON), and `curriculum/` holds the topic-definition source files. At runtime, an import script (`app/db/seed.py`, not yet implemented [at the time this note was originally written]) reads these files and writes them into `database/trainer.db`. The benefits of this design:

- Questions can be edited directly with a text editor and tracked with git.
- The SQLite file itself doesn't need to be version-controlled (it can be added to `.gitignore`).
- If the storage mechanism changes later, the source data is unaffected.
