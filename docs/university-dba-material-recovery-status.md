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
| Broader curriculum corpus (handoff Phases 2–4) | DEFERRED, not started |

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

This matches the historical claim exactly (10 / 46 / 79 / 5 / 0). None of the 130 Skill Check answers is platform-confirmed: the Skill Checks were read without answering, so the platform never showed their keys. In the export the ambiguous items are Q052, Q068, Q079, Q089 and Q104.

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
4. Optional / deferred: the broader curriculum corpus (handoff Phases 2–4).

## For a new chat (e.g. ChatGPT)

This public repository does not contain the questions. To practise, the owner provides the local files from `local_data/mongodb_university/question_export/` directly. Use the questions file for English quizzes and the answer key for post-answer explanations, and respect the provenance labels above.
