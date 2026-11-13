# MongoDB University UI Study — Round 3: authenticated observation done (DOM-based)

## Round 3 — observed (verified against the logged-in learner UI, 2026-11-13)

No question text, explanation or screenshot is reproduced here; only structure.

**Navigation / inventory (observed)**
- Dashboard (`/dashboard`) lists the learner's enrolled content as links: learning paths
  (`/learn/learning-path/...`, two variants of the DBA self-managed path) and enrolled courses
  (`/learn/course/<slug>`). The public `/learning-paths/...` page lists ~14 skills/courses, but
  only enrolled courses have a learner view; public `/courses/<slug>` pages are marketing pages
  with no lessons or quizzes. Un-enrolled courses were **not** opened or enrolled.
- Learner view = Ember SPA: sidebar of lessons; each lesson has `Learn` and `Practice` pages. A
  lesson's `Practice` page is either a quiz or a lab (the lab page says "Integrated Development
  Environment"; no questions). Course pages of the on-demand CRUD course contain videos, code
  summaries, a lab and a **Skill Check**.
- The Skill Check is a graded external assessment (iframe, "Do not navigate away"). It was not
  started, not scraped.

**Quiz DOM (observed)**
- After the learner has submitted a quiz, the page shows "QUIZ RESULTS" with
  `Review All Question Results` (read-only review) and `Retake Quiz` (never used).
- Review mode renders one question at a time in `.question__container`: stem in `.question__body`,
  options in `ul.choices__list > li.choice` with `.choice__index` (a./b./..), the learner's own
  pick via `aria-checked` + `.choice__selected-answer`, and per-option feedback in
  `.choice__response` that starts with "Correct." / "Incorrect.".
- Every option is `role=checkbox`; single vs multiple is **not** visible in the markup, so it is
  inferred from the stem ("Select one" / "Select all that apply") and from the number of correct
  options.
- Question count is shown as pager numbers (`.topic__index__number`) but they are not clickable in
  review mode; the quiz-internal `Next` button (`.quiz__container button.btn--right`) advances.
- Re-opening a quiz page after review keeps it in review mode within the session.

**DOM vs API (observed)**: the question content is present in the rendered DOM. Page requests
include `POST /graphql` and `GET /learn/scormAttempts` etc.; their bodies were **not** read.
DOM is the chosen source: simplest, no hidden endpoints, equals exactly what the learner sees.

**Skill Check (observed)**: see docs/university-review-implementation.md (Caveon Scorpion iframe, shadow DOM, 10 questions on one page, Submit Exam, Retake Assessment when a badge exists).

**Inferred / unverified**: whether un-attempted quizzes show answers (they do not render a
review, so they are recorded as `no-reviewable-questions`); behaviour for other course types
(instructor-led, SCORM) and for quizzes embedded inside non-`/practice` pages.

**Limitations**: only quizzes the learner already submitted are readable; correct answers are
captured only through the site's own per-option feedback; the Ember class names may change.

---


## Round 2 update (superseded by Round 3 above) — what is actually verified vs. not

**Actual observed findings (verified in this round):**
- A dedicated Edge window can be started with a separate profile and a local-only debug
  port (`python -m scripts.university_capture launch`), and Playwright can attach to it
  read-only (`tabs`): it listed the tab `MongoDB Courses and Trainings | MongoDB University`
  at `https://learn.mongodb.com/` (public landing page, **not signed in** — a fresh profile
  carries no session).
- The Claude in Chrome tools are not available in this Claude Code session, and WebFetch
  cannot use a logged-in session, so the attach-over-CDP route above is the working path.

**Unverified assumptions (still true until the user logs in once in that window):**
- Everything in Sections 1–4 below (quiz DOM, option markup, feedback rendering, whether
  question data arrives in the DOM or via XHR/API, typography/spacing values) remains a
  strawman or plan, not an observation. No real question, DOM outline or screenshot of an
  authenticated page has been captured yet.
- The `inspect` command records DOM outline, screenshot and *request paths only* (no
  headers, bodies or cookies); once an authenticated quiz page is open it will settle the
  DOM-vs-XHR question and the stable selectors. The collector's generic `capture` stub
  deliberately stops at "options found" until those selectors are verified.

**Hard boundaries kept:** no CAPTCHA solving, no credential entry by automation, no
cookie/token/storage reads, no auto-answering, no crawling.

---

**Honesty note up front (Round 1, still applicable to Sections 1–5)**: this document does **not** yet contain verified observations
of the real MongoDB University site. No browser-automation tool was connected in this
Claude Code session when this round of work was done — `claude-in-chrome` was checked and
declined, no Playwright MCP server is configured, and `WebFetch` cannot read authenticated
pages or the user's actual logged-in session at all. Rather than fabricate specific DOM
structure, CSS values, or screenshots as if they'd been inspected, this document instead
records: (1) the research plan/checklist ready to execute once real access exists, (2) a
generic, clearly-labeled "typical LMS quiz" strawman wireframe to react to, and (3)
directional Trainer-improvement ideas that are reasonable regardless of MongoDB
University's exact implementation. Section 5 lists how to unblock the real study.

## 1. Research plan (ready to execute, not yet executed)

Once a page-reading path exists, walk through — for a Learning Path, a Course overview,
and at least one Quiz/Knowledge Check the user is legitimately already viewing — each of
the 21 observation points the user asked for:

| # | Observation point | What to capture |
|---|---|---|
| 1 | Page layout | Overall grid: single column vs. sidebar+content vs. three-column |
| 2 | Content max-width | Computed `max-width` of the main content container |
| 3 | Sidebar / navigation | Persistent vs. collapsible, what it lists (courses? units?) |
| 4 | Header | Height, contents (logo, progress, account, breadcrumb) |
| 5 | Cards | Course/unit card anatomy: image, title, meta, progress chip |
| 6 | Typography hierarchy | Font sizes/weights for H1/H2/body/meta, font family if identifiable |
| 7 | Question layout | Where the question stem sits relative to options, spacing |
| 8 | Option/radio/checkbox styles | Custom vs. native control styling, label alignment |
| 9 | Selected state | Border/background/checkmark treatment before submitting |
| 10 | Correct state | Color, icon, animation (if any) after a correct submission |
| 11 | Incorrect state | Color, icon, whether the correct answer is also revealed |
| 12 | Explanation/feedback panel | Placement (inline per-option vs. a single panel), collapsed/expanded default |
| 13 | Previous/Next navigation | Button placement, whether "Next" is disabled until answered |
| 14 | Progress bar | Per-quiz vs. per-unit vs. per-course, visual style |
| 15 | Unit/course progress | How completion percentage is displayed at each level |
| 16 | Buttons | Primary/secondary/ghost button styles, corner radius, states |
| 17 | Spacing system | Whether an 8px-ish scale is visually apparent |
| 18 | Border radius | Consistent scale across cards/buttons/inputs? |
| 19 | Shadows | Elevation style — flat, subtle shadow, or bordered-only |
| 20 | Responsive behavior | Breakpoint behavior if the window is resized |
| 21 | Loading/transition behavior | Skeleton states, fade/slide transitions between questions |

Capture method once available: DOM structure + computed styles (read-only inspection),
plus screenshots saved to `local_data/mongodb_university/ui_reference/` (git-ignored) for
at minimum: Learning Path, Course overview, Question (unanswered), Selected option,
Correct-answer state, Incorrect-answer state, Explanation panel, Progress state — matching
the 8 reference screenshots the user asked for.

**Boundary, restated**: observe and describe only; never copy MongoDB University's actual
CSS/JS/markup/logos/image assets into this repo. The goal is a MongoDB-*inspired* learning
interface for this Trainer, built from scratch, not a clone.

## 2. Strawman wireframe (generic LMS pattern — NOT a verified MongoDB University screenshot)

This is a plausible, commonly-seen structure for this *class* of product (course platform
+ knowledge-check quiz), offered only as a starting point to confirm or correct against
the real site once observation is possible. Treat every box below as a hypothesis.

```
┌─────────────────────────────────────────────────────────────────────┐
│ [Logo]      Learning Path > Course Name > Unit 3        [Progress ●●●○○] [Account] │
├───────────────┬─────────────────────────────────────────────────────┤
│ SIDEBAR       │  Unit 3: Diagnosing Performance Issues               │
│               │  ─────────────────────────────────────────          │
│ ✓ Unit 1      │  Question 4 of 6                                     │
│ ✓ Unit 2      │                                                      │
│ ▸ Unit 3      │  Which command should you run to find operations    │
│   Unit 4      │  that have been running for more than 30 seconds?   │
│   Unit 5      │                                                      │
│               │  ( ) db.serverStatus()                               │
│               │  (•) db.currentOp({"secs_running": {$gte: 30}})      │
│               │  ( ) db.stats()                                      │
│               │  ( ) rs.status()                                     │
│               │                                                      │
│               │  [ Submit Answer ]                                   │
│               │                                                      │
│               │  ✓ Correct                                           │
│               │  ┌──────────────────────────────────────────────┐   │
│               │  │ Explanation: currentOp() with a secs_running │   │
│               │  │ filter finds long-running ops directly...    │   │
│               │  └──────────────────────────────────────────────┘   │
│               │                                                      │
│               │           [ ← Previous ]         [ Next → ]          │
└───────────────┴─────────────────────────────────────────────────────┘
```

## 3. Directional Trainer-improvement ideas (defensible regardless of exact MongoDB University styling)

These are improvements this Trainer's current Practice UI (`app/static/index.html` /
`app.js`) could reasonably make, independent of confirming exact MongoDB University
pixel values — they're general best-practice gaps worth closing either way, listed against
the 10 things the user specifically wants improved:

1. **Question readability** — increase line-height and max-width on the question-text
   block (currently plain `.question-text` with no explicit reading-width constraint);
   consider a slightly larger font-size for the stem vs. options to establish hierarchy.
2. **Option spacing** — current `.option` styling is functional but tight; a well-known
   LMS pattern is more generous vertical padding per option (44–56px touch target height)
   with a visible hover state before selection.
3. **Selected state** — currently relies on the native radio/checkbox only; a bordered/
   tinted container around the selected option (as this doc's wireframe shows) reads more
   clearly at a glance, especially for "select all that apply" questions.
4. **Correct/Incorrect feedback** — current implementation already does inline
   per-option annotation (`.option-explanation`) plus a result banner — this is already a
   reasonable pattern; a possible refinement is a subtle color-coded left border on each
   option (green/red) in addition to the checkmark/cross prefix already used.
5. **Explanation presentation** — currently a single plain-text block; consider visually
   separating "why this is right" from "why the wrong options are wrong" (e.g. the
   explanation block first, then a divider, then per-option notes — which the current
   per-option annotations already partially achieve).
6. **Progress indicator** — currently only a text label ("Question X of Y"); a slim
   progress bar alongside it would match common LMS conventions and give an at-a-glance
   sense of remaining length.
7. **Question number** — already shown via the progress label; could be visually
   promoted (larger/bolder "4 / 10") rather than folded into a sentence.
8. **Course/Domain context** — Random Practice already surfaces per-question `domain` via
   `meta-domain`; could add the `topic` name as a secondary breadcrumb-style chip for
   extra context, similar to how a course platform shows Course > Unit.
9. **Next Question flow** — current flow requires a manual click on "Next Question"
   after seeing feedback, which is fine; a subtle addition would be auto-focusing the
   Next button once feedback renders, so keyboard users can move on quickly.
10. **Overall professional feel** — mostly a matter of consistent spacing/typography
    scale rather than a redesign; the existing App Shell + design-token system
    (`app/static/css/tokens.css`) is a reasonable foundation to extend rather than replace.

**None of these have been implemented this round** — per the instruction not to make large
changes to the existing Trainer before reconnaissance is done, and because items 3–6
specifically should be revisited once real MongoDB University reference screenshots exist,
in case the actual site does something more specific worth matching more closely.

## 4. What should NOT be copied directly (principle, not yet a specific finding)

Regardless of what real observation eventually shows: never reuse MongoDB University's
actual CSS files, JS bundles, image/logo assets, or exact color hex values scraped from
their stylesheets. This Trainer's existing design-token system (`tokens.css`) should stay
authoritative — at most, *proportions and interaction patterns* (spacing rhythm, state
treatment, information hierarchy) are worth borrowing, expressed through this project's
own tokens.

## 5. How to unblock the real study

Any one of these would let Part B/C/D/G of this round actually happen:

- Run `/chrome` to connect the Claude in Chrome extension, then log in to MongoDB
  University normally in that browser tab; I can then read the DOM/computed styles of
  whatever you're already viewing (read-only, no auto-clicking through quizzes, no
  auto-answering).
- Alternatively: manually take screenshots of the pages/states listed in Section 1 and
  share the image files — I can analyze layout/hierarchy/spacing from static images even
  without live DOM access (less precise for exact computed-style values, but sufficient
  for the wireframe/redesign-proposal purpose).
- Alternatively: if a Playwright MCP server is configured for this project later, that
  would also work and could additionally support the Question Collector prototype (Part
  C), since it can read page content, not just take screenshots.

Until one of these happens, Sections 1–4 above remain the extent of this round's UI-study
deliverable.
