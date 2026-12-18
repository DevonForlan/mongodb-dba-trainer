# MongoDB University DBA curriculum recovery and study-material consolidation

**Task owner:** local Claude Code session.  
**Status:** REQUESTED — not yet executed or accepted.  
**Baseline:** repository master as observed at `1d6dc165d438dcb85ffa37c0733107246b739877`.  
**Request date:** 2026-12-18.

## Goal

Resume the previous MongoDB University research after the working directory was moved into OneDrive and the old Claude Code session no longer appears under `claude -r`. Recover the previous work from local evidence and Git history, independently audit the complete official MongoDB Associate DBA learning path (Self-Managed, plus shared fundamentals and any officially required prerequisites), and produce a comprehensive local Markdown study corpus suitable for continued interactive learning in a new chat. This is a curriculum/material recovery task, not a trainer feature-development task or a new exam-question generation task.

The owner will start Claude Code in the relocated repository. Resolve the actual root via `git rev-parse --show-toplevel`, not a hard-coded machine path. This public repository intentionally does not contain the private local materials.

## Read first / evidence already located

- README.md, CLAUDE.md, .gitignore
- docs/university-review-implementation.md, docs/university-review-bank-design.md, docs/mongodb-university-ui-study.md
- docs/course-material-dba-inventory.md, docs/course-material-dba-mapping.md (separate instructor/company training corpus; do not confuse with University)
- docs/certification-sources.md, docs/certification-objective-map.md, docs/certification-coverage-gap.md
- scripts/university_capture.py, scripts/university_collector.py, app/services/university_store.py, curriculum/topics.json
- Git commits 43b7156, 68dae2b, 68cf64f, 38318ba, 179518b, 8bc44d7, 1d6dc16; inspect log/diffs and any applicable issues/PRs.

Historical repository documentation reports 14 courses scanned, 11 free enrollments, 10 lesson-quiz questions and 130 skill-check questions (140 total); answer provenance: 10 platform_verified, 46 official_source_verified, 79 research_inferred, 5 ambiguous, 0 unresolved. Certification Practice has a separate 200-question bank. These are dated claims, not verified current local counts or proof of complete lesson coverage.

Critical gap: the existing collector selects quiz pages and skips video, code-summary, lab, Learn and Conclusion content. Documentation also contains older contradictory statements (e.g. 8 questions, unenrolled courses not accessed), so reconcile chronological claims against later commits and actual local files. Do not infer lesson coverage from question counts or course enrollment.

## Phase 1 — Recover history and inventory (read-only)

1. Verify repository root, remote, HEAD, status, branches and latest remote commit; fetch read-only if needed. Never reset, overwrite uncommitted work, force-push, or relocate files. If behind, preserve user's working tree and use remote refs to read latest documents.
2. Inspect repository-local logs, .claude (if present), local_data/mongodb_university/ (including collector.log, inventory.json, inventory-enroll.json, inventory-skillchecks.json, collect_state.json, collected/*.json, answer_research.json, university.db, ui_reference/, any existing course-material exports). Treat browser profiles, credentials, cookies, token-bearing logs and unrelated personal files as excluded. Do not read secrets or copy raw sensitive logs. Use read-only SQLite inspection if needed, not a migration or sync.
3. Locate prior Claude Code project history under the user's Claude configuration/project storage (normally %USERPROFILE%/.claude/projects on Windows; honor CLAUDE_CONFIG_DIR if set). The encoded old project path may differ from the OneDrive path. Identify only relevant mongodb-dba-trainer directories/session metadata and matching project JSONL transcripts; filter to this task, parse cautiously and redact secrets. Inspect relevant old/new paths, session IDs, dates, commands, results and references. Consider existing project-local handoff notes or logs and any user-provided exports. Do not modify history files, copy them wholesale to a new project directory, or upload them. If prior logs cannot be read, record the concrete reason and proceed with repository/local evidence.
4. Build a chronological recovery timeline with evidence pointers (commit SHA, relative file path, line or record ID, timestamp), actions completed, missing items and known contradictions. Distinguish observed results from historical claims and inference.
5. Inventory actual existing local materials, deduplicate with hashes/IDs, distinguish quiz data, textbook lesson content, instructor PDFs and AI-authored summaries. Reconcile actual counts, file sizes and course/unit/lesson identities, without modifying the source. Check for OneDrive placeholders and explain missing/unavailable files; do not silently treat an unhydrated or empty placeholder as content.

## Phase 2 — Official scope and coverage audit

1. Establish the authoritative certification study guide and official MongoDB University DBA Self-Managed learning path available to the owner, capturing official URLs, exact course titles, order, version, date checked and any associated foundational courses. Record historical vs current syllabus changes. Atlas-only/other certification content is separate unless explicitly part of the DBA path.
2. Build a course-by-course, chapter-by-chapter, lesson-by-lesson manifest. For every page, distinguish readings/training text, video and available official transcript, code summary/recap, diagrams/tabs/interactive explanations, lab instructions, resource links, conclusion, practice quizzes and Skill Checks. Include prerequisites and official objectives, and record expected versus recovered counts by resource type.
3. Assign each item a status: VERIFIED_EXISTING, PARTIAL, REFERENCE_ONLY, MISSING, ACCESS_BLOCKED, NOT_APPLICABLE. Store evidence URL, locally authorized source pointer, inspection date, completeness reason, and next action. A title, link, navigation entry, question, finished enrollment or AI summary alone does not count as recovered lesson body. Transcript availability must not be guessed.
4. Use normal authorized access to official course pages and public official docs for gaps, only within platform terms and permitted personal-study use. Existing logged-in learner UI may be read normally if authorized; do not attempt bypass, scraping hidden APIs, capture tokens, mass download video or copy restricted content. Never start/retake/submit scored assessments or click enrollment/payment controls during this task; existing locally available quiz records may be inventoried for personal revision and kept separate. Do not rely on the old collector's skillchecks/enroll commands. If a page requires manual login or access permission, report that bounded blocker and continue independent work. Do not redistribute proprietary material or extensive verbatim course text. Produce original notes, limited permitted excerpts if needed, and official links; preserve already lawfully held originals in their existing local locations. Do not mislabel a public-doc-based replacement as official University lesson text.
5. Verify technical explanations against appropriate MongoDB official docs (prioritize 8.0 for the Self-Managed curriculum where relevant; label differences, version-specific syntax, and uncertain claims). Identify any exam objectives absent from the learning path; add clearly distinguished supplementary notes.

## Phase 3 — Deliver a personal local learning corpus

Use a new git-ignored directory `local_data/mongodb_university/dba_material_handoff/`, unless an existing dedicated export location is demonstrably preferable (document it). Keep existing JSON, databases, question bank, progress and application unchanged. Use UTF-8 Markdown and structured inventory JSON/CSV. Suggested deliverables:

- `00_INDEX.md`: purpose, exact scope, TOC with links, course list, learning order, how to use this corpus in another chat.
- `01_RECOVERED_HISTORY.md`: chronology and earlier decisions, redacted evidence references, source confidence, limitations of previous session recovery.
- `02_CURRICULUM_COVERAGE.md` and `curriculum_manifest.json` (optionally CSV): all official courses/units/lessons, resource types, coverage status and source references.
- `courses/<ordered-course-slug>.md` (split by lesson if large): complete original, detailed Traditional Chinese study notes preserving English course/lesson names, technical terms, commands, key English vocabulary, conceptual models, examples, workflows, common traps, version boundaries, official reference links; each section labeled University-derived notes vs official documentation supplement vs AI synthesis. Address all known lessons, not just code snippets; link diagrams/transcripts/labs where available and describe them in original language. If inaccessible, say so explicitly and leave actionable gap references. Do not invent original course text.
- `03_DBA_OBJECTIVE_MAP.md`: official exam objectives cross-referenced to course/lesson notes and gaps; practical DBA-only knowledge marked separately, no unsupported exam weights or pass-score claims.
- `04_EXISTING_QUIZ_INVENTORY.md`: existing local quiz counts by course/provenance and reference pointers, unresolved/ambiguous answers, distinct from newly authored notes; no new real assessment collection or reproduction in public Git.
- `05_GAPS_AND_NEXT_ACTIONS.md`: exact missing course/lesson/resource, attempted resolution, blocker, remediation, prioritized study sequence.
- `06_NEW_CHAT_HANDOFF.md`: self-contained learning baseline, how to read the corpus, source taxonomy, known gaps, instructions for English quizzes and full Traditional Chinese/English post-answer explanations, official references and progress tracking. Do not invent previous chat results.
- `07_COMPLETENESS_REPORT.md`: actual coverage denominators and numerator per resource type/course, separately report source availability and study-note coverage; explicit partial/blocked counts, evidence-based acceptance checklist.
- `MongoDB_DBA_University_Study_Material_Complete.md`: consolidated original study notes and handoff, suitable for the owner's private use in a new chat, with links or stable IDs referring to the detailed course files. Optionally create a local ZIP of only generated sanitized notes/manifests, excluding raw third-party content, proprietary question banks, logs, SQLite databases, credentials and browser state.

Prioritize clear, substantive technical teaching over superficial summaries. Include precise commands and distinguish mongosh, OS shell, admin commands and UI. Use scenario explanations for replication, write/read concerns, election, sharding, indexes, explain/profiler, monitoring, backup/restore, TLS/authentication/authorization/encryption, resilience, BSON/data modeling, CRUD/aggregation and transactions insofar as supported by actual scope. Maintain the user's preferences: Traditional Chinese prose, English terminology and exam practice, no emojis, objective evidence-based distinctions.

## Phase 4 — Validation and GitHub status

- Reconcile official path manifest with actual local sources, ensure unique course/lesson IDs, ensure every expected item has a nonempty status and source URL or an honest missing-source reason, verify indexes/internal links, check examples against official docs and flag uncertainty.
- Check no existing trainer DB/progress/question files have been altered, and verify generated data is git-ignored (`git check-ignore` and `git status --short`). Never delete files or commit data, raw curricula, quiz/options, raw transcripts/logs, absolute personal paths, company material, screenshots, browser state, credentials or tokens. The repository is PUBLIC. Only a sanitized task status/report containing permissible aggregate counts, non-sensitive source URLs, relative deliverable names and outstanding limitations may be committed/pushed to GitHub (prefer `docs/university-dba-material-recovery-status.md`). No secret, company or proprietary content in that report. Preserve unrelated local changes; no force push.
- Update progress incrementally in the local output directory, with a resumable checkpoint. Complete phases in this run without waiting for repeated approvals for ordinary read-only research/documentation. For genuine availability/permission blockers, log them and continue all unblocked work.
- Final report in Traditional Chinese: actual recovered log/session scope, official course/lesson counts, resource-type coverage, differences from prior GitHub claims, remaining gaps, exact local output paths, checks run and sanitized GitHub status commit link. Do not claim complete source recovery if any lesson cannot be independently accounted for. If earlier session is unavailable, that is a limitation rather than a reason to abandon the curriculum audit.

## Acceptance

Done means the official scope and all known lessons are accounted for, the private learning corpus exists and is usable, coverage and gaps are independently auditable, no restricted data left the local machine, required validation has been performed, and a truthful sanitized status is available on GitHub. A plan alone, collector rerun, 140-question count, or successful app launch is not completion.
