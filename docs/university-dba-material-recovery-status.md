# University DBA question export — status (2026-12-18)

Sanitized progress report for the task in [`university-dba-material-recovery-handoff.md`](university-dba-material-recovery-handoff.md) (PRIORITY OVERRIDE: private export of the existing University question bank). This file has only aggregate counts and relative paths. The question text, options, answers, explanations, logs and databases stay on the owner's machine and are not in this public repository.

## Status

| Item | Status |
|---|---|
| Recover existing University questions | DONE: 140 of 140 recovered |
| Private Markdown/JSON export | DONE (local, git-ignored) |
| Validation | DONE: 10/10 checks pass |
| Trainer UI/API | Not touched (not needed) |
| Git repository repair after OneDrive move | DONE (see below) |
| Broader curriculum corpus (handoff Phases 1–4) | DONE with documented gaps (second run, 2026-12-18; see "Curriculum corpus" below) |

## Recovered counts

- Unique questions: **140** (historical expectation 140: match). Raw records 140, duplicate fingerprints 0.
- Assessment type: Lesson Quiz **10**, Skill Check **130**.
- Question type: single answer **134**, multiple answers **6**.
- Courses: **14**, 10 questions each. All records carry the learning path label "MongoDB Database Admin Path (Self-Managed) v1".
  - "MongoDB and the Document Model": 10 Lesson Quiz items, no Skill Check.
  - Each of the other 13 courses has 10 Skill Check items: MongoDB Overview; CRUD Operations in MongoDB; Fundamentals of Data Transformation; Indexing Design Fundamentals; Query Optimization; Performance Tools and Techniques; Monitoring Tooling; Cluster Reliability; Data Resilience: Self-Managed; Sharding Strategies; Secure MongoDB Self-Managed: AuthN and AuthZ; Networking Security: Self-Managed; Encryption at Rest.
- The separate AI-generated certification practice bank (`questions/`) is excluded from this export.

## Answer provenance

| Provenance | Count | Meaning |
|---|---:|---|
| platform_verified | 10 | Shown as correct on the University quiz review page (Lesson Quiz only) |
| official_source_verified | 46 | Supported by official MongoDB docs; not confirmed by the platform |
| research_inferred | 79 | Inferred from model knowledge; not confirmed |
| ambiguous | 5 | More than one option defensible; low confidence |
| unresolved | 0 | |

This matches the historical claim exactly (10 / 46 / 79 / 5 / 0). None of the 130 Skill Check answers is platform-confirmed: the Skill Checks were read without answering, so the platform never showed their keys. In the export the ambiguous items are Q056, Q065, Q073, Q100 and Q106. (Correction 2026-12-18: an earlier version of this line listed Q052, Q068, Q079, Q089 and Q104; those are neighbouring items. Re-checked against the export JSON fingerprints and the local export report.)

## Validation (all PASS)

1. Every fingerprint exported exactly once (140/140).
2. Every fingerprint appears exactly once in the questions file.
3. Every fingerprint appears exactly once in the answer key.
4. Option IDs are unique per question, with at least 2 options each.
5. Every answer key refers to a valid option ID.
6. Every single-answer question has exactly one key.
7. The questions file has no answer metadata.
8. The questions file has no platform explanation text.
9. Text, options, key and provenance match the local `university.db` (opened read-only) for all 140 items.
10. Source files are unchanged (SHA-256 before and after the export).

## Recovery sources (local, not in Git)

- `local_data/mongodb_university/collected/*.json`: 14 files, 140 records.
- `local_data/mongodb_university/answer_research.json`: 130 Skill Check answer records.
- `local_data/mongodb_university/university.db`: independent cross-check only.
- Earlier Claude Code project transcripts (before and after the OneDrive move) were searched. They contain no question records beyond the local files. The 165/190-question counts mentioned there belong to the separate AI-generated bank.

## Local deliverables (git-ignored)

Folder: `local_data/mongodb_university/question_export/`

- `MongoDB_University_DBA_Questions.md`: questions and options only, Q001–Q140 grouped by course.
- `MongoDB_University_DBA_Answer_Key.md`: answers, provenance, confidence, explanations and doc URLs.
- `MongoDB_University_DBA_Export_Report.md`: full completeness report.
- `mongodb_university_dba_questions.json`: structured data for future interactive quizzes.
- `export_university.py`: reproducible export script (read-only on the sources).

## Known gaps

- Official explanations exist only for the 10 Lesson Quiz items. The 130 Skill Check items have research rationale only, and 79 of them have no documentation URL.
- No Lesson Quiz items were captured for 13 courses, and no Skill Check items for "MongoDB and the Document Model".
- Course lesson bodies, videos, labs and transcripts were never collected. That work is the deferred curriculum task.

## Git repository repair (OneDrive move)

- **Symptom:** `git fetch` failed with `bad object refs/heads/master - 複製`. OneDrive had created "- 複製" (copy) duplicates of 31 files inside `.git`. The duplicates held the real latest state (master `1d6dc16`, matching index and reflogs). The original names held a stale state (master `7f0519f`), and 19 original files were unreadable cloud-only placeholders.
- **Check before the fix:** `7f0519f` is an ancestor of `1d6dc16`, so the fix was a fast-forward and no commit was lost. The duplicate pack was byte-identical to the original. The copied reflogs were complete supersets of the originals.
- **Backup:** a full `.git` backup and the locally differing working-tree files were copied to a local folder outside OneDrive before any change.
- **Fix:** master and origin/master restored to `1d6dc16`; index rebuilt from that commit with no working-tree change; the duplicate reflogs and metadata promoted over the stale or placeholder originals; exact duplicates removed; multi-pack-index regenerated. Then fetch and `--ff-only` merge to `f2128c1`.
- **Result:** `git fsck --full` is clean, no garbage, fetch works, and master is even with origin/master.

## Next tasks

1. **Owner decision: working tree regressions.** 10 tracked files differ from HEAD. Six of them (`.gitignore`, `README.md`, `app/main.py`, `app/static/css/pages.css`, `app/static/index.html`, `app/static/js/shell.js`) are exactly the older `7f0519f` versions, rolled back by OneDrive. Two docs and `scripts/university_collector.py` are pre-milestone drafts that match no commit. `CLAUDE.md` has an intentional local addition. Nothing was restored or committed. Restoring the six rolled-back files with `git restore` is optional and only matters if the Trainer is used again.
2. **Owner decision: OneDrive duplicates in the working tree.** 182 untracked "- 複製" duplicate files are still in the working tree and were left in place. Consider moving the repository out of OneDrive, or excluding it from sync, to prevent recurrence.
3. Optional: check the 79 research_inferred and 5 ambiguous Skill Check answers against official MongoDB docs only (no platform interaction, no scored assessments). Keep them labeled as not platform-confirmed.
4. Done in the second run: the broader curriculum corpus (see below). Remaining curriculum gaps are listed there.

## For a new chat (e.g. ChatGPT)

This public repository does not contain the questions. To practise, the owner provides the local files from `local_data/mongodb_university/question_export/` directly. Use the questions file for English quizzes and the answer key for post-answer explanations, and respect the provenance labels above.

## Curriculum corpus (handoff Phases 1–4) — second run, 2026-12-18

The owner asked in a separate session for the full curriculum task (Phases 1–4). It ran after the export above. Everything it produced is private and local: original Traditional Chinese study notes, structured manifests and a private cache of page text. All of it sits in the git-ignored folder `local_data/mongodb_university/dba_material_handoff/`. This section has aggregate numbers only.

### Official scope (observed 2026-12-18, public pages)

- Learning path: **MongoDB Database Admin Path (Self-Managed)**, https://learn.mongodb.com/learning-paths/mongodb-database-admin-self-managed-path (the `mongodb-dba-certification-learning-path` URL shows the same path). It has **13 Required Skills**, listed at 13 hours. Completing it gives 50% off the exam.
- In path order: MongoDB Overview; CRUD Operations in MongoDB; Fundamentals of Data Transformation; Indexing Design Fundamentals; Query Optimization; Sharding Strategies; Monitoring Tooling; Cluster Reliability; Data Resilience: Self-Managed; Performance Tools and Techniques; Secure MongoDB Self-Managed: AuthN and AuthZ; Networking Security: Self-Managed; Encryption at Rest.
- Elective exam page (https://learn.mongodb.com/courses/database-administrator-certification-exam): 66 questions, multiple choice, online proctored, English, 90 minutes, no prerequisites, USD 150. This is the current official statement; `config/exam_profile.json` still says 75 (marked NEEDS_VERIFICATION in `certification-sources.md`) and was not changed by this run.
- "MongoDB and the Document Model" (where the 10 Lesson Quiz items come from) is **not** in the current path. Its public catalog page now renders a search page, so it is treated as a historical/foundational supplement.

### Method

- The public learning path, course and learner pages were rendered with headless Microsoft Edge as an **anonymous guest**, using a fresh temporary profile for each worker. This is normal page navigation: no login, no clicks or form input, no hidden APIs and no tokens.
- Correction to `university-review-implementation.md` (2026-11-13): "un-enrolled courses only have public marketing pages … no learner view" no longer holds. Guest learner pages show the full lesson sidebar and the official English video transcripts.
- Skill Check pages and other scored assessments were never opened. Lab IDEs were not launched. The owner's dedicated browser profile was found logged out and was not used for content.
- Page text was cached privately for personal study only. The study notes are original summaries, not translations or reproductions of course text.

### Coverage (denominator = every page in each course's official sidebar, plus one Skill Check per course)

| Resource type (13 path courses) | Items | Available and noted | Partial | Missing | Access blocked | Reference only |
|---|---:|---:|---:|---:|---:|---:|
| Video (official transcript) | 73 | 73 | 0 | 0 | 0 | 0 |
| Code summary / code recap | 43 | 42 | 1 | 0 | 0 | 0 |
| Reading / conclusion | 14 | 14 | 0 | 0 | 0 | 0 |
| Lab (in-browser IDE) | 13 | 0 | 0 | 0 | 13 | 0 |
| Page not found / failed to render | 2 | 0 | 0 | 2 | 0 | 0 |
| Skill Check (scored) | 13 | 0 | 0 | 0 | 0 | 13 |
| **Total** | **158** | **129** | **1** | **2** | **13** | **13** |

- Every one of the 158 items has a unique ID, a status, a source URL and a reason. Every lesson slug is covered by a course note file (13/13 courses). The non-path supplement adds 8 more items.
- The study notes are about 490 KB in total, one file per course. Each section is labelled University-derived, official-docs supplement (MongoDB 8.0) or AI synthesis. There is also a DBA supplement for topics the path does not teach in depth: replica set internals, write/read concern, mongod configuration, upgrades/FCV, WiredTiger, transactions, logging and backup tools.
- All 258 unique official-doc links were checked over HTTP, and 5 broken links were fixed. Note: the unversioned `docs/manual/` URLs now resolve to 9.0, and `docs/v8.0/manual/...` returns 404, so the notes use `docs/v8.0/<path>`.
- While writing the notes, errors were found in several official code summaries and transcripts (wrong field or method names, unbalanced braces, an incorrect member state code, an incomplete firewall rule set). Each is corrected and flagged in the private notes.

### Remaining gaps

1. Official DBA Exam Study Guide body: **not obtained**. It is an embedded PDF viewer loaded through a short-lived signed URL, which was deliberately not used. The objective map therefore still uses the reconstructed objectives in `curriculum/certification_objectives.json`. The owner can open the guide normally and save it locally.
2. 13 labs: instructions live inside the in-browser IDE, which was not launched.
3. 13 Skill Checks: not opened (scored).
4. 3 pages: one failed to render repeatedly (it may not exist), one returns a not-found page, and one rendered only partially.
5. No command was executed against a real `mongod`; runtime verification is 0.
6. `database/trainer.db` is an OneDrive online-only placeholder and could not be read on this machine (read-only checks returned I/O errors). It was not modified. Only matters if the Trainer is used again.

### Integrity checks

- SHA-256 of all 37 existing question, curriculum and University data files is identical before and after the run. `trainer.db` size, mtime and attributes are unchanged.
- The output folder is git-ignored (`git check-ignore` confirmed). This session made no git changes in the owner's working tree. This report was committed from a separate clean clone.
