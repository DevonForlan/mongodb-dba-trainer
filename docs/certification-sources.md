# Certification Sources (M9 Research Source Log)

This document records every source consulted during M9 while building [`docs/certification-objective-map.md`](certification-objective-map.md) — sources whose content **was successfully read**, sources that were **technically unreadable**, and sources **explicitly excluded and not relied upon**. The goal is to let anyone (including a future Claude session) reproduce or re-verify this investigation, rather than simply trusting the mapping document at face value.

**Investigation date: 2026-08-26.** MongoDB's certification pages get redesigned and Study Guide content gets updated over time; this record only reflects the state as observed on this date.

---

## Major Technical Limitation (must be stated up front)

The actual content of MongoDB's official Study Guide is entirely hosted on `learn.mongodb.com`, a **JavaScript-rendered single-page application (SPA)**. The WebFetch tool used in this investigation converts pages to text before reading them, but for this domain it **could only retrieve the `<title>`, not the actual rendered course content** (e.g. the objective list, module outline). This was reproduced on every single `learn.mongodb.com` link listed below — it is not a one-off failure.

**Practical implication**: this mapping **cannot** be "a verbatim transcription from directly reading the official Study Guide." It is a **best-effort reconstruction** built by combining: (1) the handful of official pages whose content could actually be read (the main `mongodb.com` domain, `mongodb.com/community/forums`), (2) fragments quoted by users/staff on the official forums, and (3) reasonable inferences from cross-referencing multiple unofficial secondhand sources — it is not an official verbatim transcript. Anywhere the content could not be directly confirmed from sources of type (1) or (2), the mapping tags it `NEEDS_VERIFICATION`.

**Suggestion**: if you (the user) can log into `learn.mongodb.com/learn/course/mongodb-associate-dba-exam-study-guide` with a real browser and paste the actual objective list back to me, this mapping can be upgraded from "best-effort reconstruction" to "official verbatim cross-reference."

---

## Official Sources (content readable, higher confidence)

### 1. MongoDB Professional Certification Overview Page

- **URL**: https://www.mongodb.com/resources/services/mongodb-professional-certification
- **Purpose**: official explanation of the overall format and covered topics for the "Developer / DBA certifications"
- **Accessed**: 2026-08-26
- **Content directly readable**: yes
- **Observed (direct quotes)**:
  - "Exams are conducted online and last 90 minutes, with questions formatted as multiple choice"
  - "We offer professional certification for both Developers and DBAs"
  - "We hold exam periods on a monthly basis – check the schedule at MongoDB University"
  - Covered topics list: "MongoDB's design philosophy and architecture, CRUD operations, data modeling, indexing and performance, aggregation, replication, sharding"
- **Important Notes**:
  - This list appears to be a topic overview **shared** between the Developer and DBA exams; it's unclear whether it's DBA-specific or complete (e.g. it doesn't mention Security, Backup, or Server Administration, but other sources indicate these are covered on the DBA exam)
  - No question count, passing score, or validity period is listed

### 2. MongoDB Developer Community Forums — C100DBA Discussion Thread (staff reply)

- **URL**: https://www.mongodb.com/community/forums/t/c100dba-mongodb-certified-dba-associate-exam/95637
- **Purpose**: verify question count/time limit and confirm whether an official staff reply exists
- **Accessed**: 2026-08-26
- **Content directly readable**: yes
- **Observed**:
  - Original reply author: **Kanika Singla (tagged as MongoDB staff)**, posted **2019-08-07**
  - Direct quote: "There will be 60 questions to be answered in 90 minutes without any negative marking."
  - Recommended preparation courses: M001 (MongoDB Basics), M103 (Cluster Administration), M201 (MongoDB Performance), M310 (MongoDB Security), M312 (Diagnostics & Debugging)
- **Important Notes (very important)**:
  - **This post is from 2019 and discusses the certification code "C100DBA" (MongoDB Certified DBA Associate)**, which **may not be the same certification** as the current `exam_name` "MongoDB Associate Database Administrator" in our project's `config/exam_profile.json` (see the Official Source Conflict section below).
  - The figure of 60 questions is **very likely the old C100DBA format and cannot be directly assumed to be the current Associate Database Administrator exam's question count**.

### 3. MongoDB Developer Community Forums — "DBA Practice Questions and Exam Objectives" Discussion Thread

- **URL**: https://www.mongodb.com/community/forums/t/dba-practice-questions-and-exam-objectives/252545
- **Purpose**: verify whether the Study Guide has a formally numbered objective structure
- **Accessed**: 2026-08-26
- **Content directly readable**: yes
- **Observed**:
  - Original poster: Marcus_Peck, **2023-11-07**
  - Direct quotes (a candidate directly citing objective numbers and wording from the Study Guide):
    - **"1.4 Identify the function of sharding"**
    - mentions the candidate's belief that "exam objective 2.17 is a duplicate of 2.1" (implying numbering extends at least as far as 2.17)
    - mentions "3.1 on index performance" (3.1 relates to index performance)
  - MongoDB staff (Heather_Davis) reply: asks the candidate to email `certification@mongodb.com`, **does not publish the full objective list on the forum**
- **Important Notes**:
  - This confirms that the official Study Guide **does** use a "Domain.Objective" numbering scheme (e.g. 1.4, 2.1, 2.17, 3.1) — this structure itself is credible
  - But MongoDB itself chose not to publish the complete objective list on the forum, redirecting instead to a private email address — meaning the full list's content currently cannot be obtained by crawling public web pages alone
  - This thread is from 2023; MongoDB has restructured its certification program since then (see the Official Source Conflict section below), so whether this numbering structure still applies to the current version also needs manual re-confirmation

### 4. `university.mongodb.com/exam/guide` (old link, now redirected)

- **URL**: https://university.mongodb.com/exam/guide → 308 redirect to `https://learn.mongodb.com/catalog?query=exam%20aid`
- **Purpose**: the "official Study Guide" link referenced in the 2019 forum post
- **Accessed**: 2026-08-26
- **Content directly readable**: no (redirects to the learn.mongodb.com SPA, which is equally unreadable)
- **Important Notes**: this link itself is now dead, indicating MongoDB has restructured its site at least once, which corroborates the inference that "the 2019 C100DBA format may be outdated."

---

## Official Sources (content unreadable, logged to avoid repeated attempts)

| URL | Method Attempted | Result |
|---|---|---|
| `learn.mongodb.com/pages/mongodb-associate-database-administrator-exam` | WebFetch | Only the `<title>` was retrieved |
| `learn.mongodb.com/learn/course/mongodb-associate-dba-exam-study-guide/main/mongodb-associate-dba-exam-study-guide` | WebFetch | Only the `<title>` was retrieved |
| `learn.mongodb.com/courses/database-administrator-certification-exam` | WebFetch | Only the `<title>` was retrieved |
| `www.mongodb.com/certification` | WebFetch | HTTP 404 |
| `web.archive.org/web/...` (attempting to find a historical snapshot) | WebFetch | The tool itself reported it could not access `web.archive.org` |

## Unofficial Sources (cannot be treated as ground truth, for cross-referencing/uncertain-information reference only)

Per the user's instructions, the following sources **cannot** serve as a basis for the official objective mapping — M9 did not cite their specific questions or answer content, using them only to cross-check whether the high-level topic list was consistent:

- Udemy course pages (multiple, claiming 66 questions)
- SkillCertPro, ValidExamDumps, Study4Exam, DumpsBase, Pass4Success, CertsHero (exam-dump sites, claiming 132 questions, a 90% pass rate, and various other figures, inconsistent with each other, and explicitly exam-dump in nature)
- DataCamp Blog (`datacamp.com/blog/mongodb-certification`) — an unofficial third-party educational blog, not a dump, but also not official MongoDB documentation. Its content overlaps heavily with the official professional-certification page ("Philosophy and features, CRUD operations, indexing, server administration, monitoring, security, replication, and backup and recovery"), and may have been compiled based on the official page, though it cannot be ruled out that it was independently summarized. **Used only as weak corroborating support that "these topic names are probably correct," not relied upon for any of its details that aren't confirmed by an official page** (e.g. it itself admits it doesn't list a question count or passing score)
- Various "MongoDB Certification 2026" ranking/overview sites (TrueCert, etc.)

---

## Official Source Conflict (formally recorded)

### Conflict 1: Exam Name/Version

- The 2019 official forum staff reply discusses **"MongoDB Certified DBA Associate (C100DBA)"**
- Around 2024 (inferred from aggregated WebSearch results, **not directly confirmed verbatim from an official announcement**) MongoDB restructured its certification program; the name currently used on `learn.mongodb.com` and in our project's `config/exam_profile.json` is **"MongoDB Associate Database Administrator"** (no C100DBA code)
- **It cannot be confirmed** whether these are "the same exam renamed" or "an entirely different exam"
- **The project's current approach**: use `exam_name = "MongoDB Associate Database Administrator"` (the current name), since this is what is actually being sold and administered on `learn.mongodb.com` today. C100DBA-related information (e.g. the 60-question count) **is retained as a record but not adopted as the current format**.

### Conflict 2: Question Count

| Source | Question Count | Confidence |
|---|---|---|
| Official forum staff reply (2019, C100DBA) | 60 questions | Official, but **possibly an outdated exam version**, currency in doubt |
| Our project's existing `config/exam_profile.json` | 75 questions | **This investigation could not trace the original source of this number**; it is very likely an unverified estimate from M7 development |
| Udemy course page description (unofficial) | 66 questions | Not adopted, reference only |
| Paid exam-dump site (unofficial, claims a 2026-06 update) | 132 questions | Not adopted, and diverges too far from every other figure — lowest confidence |

- **The project's current decision**: keep `config/exam_profile.json`'s `question_count` at **75 for now**, but mark its `certification_relevance` as `NEEDS_VERIFICATION`, since no official source confirms this figure. **This is not "confirming that 75 is correct" — it's "keeping the status quo rather than swapping in an equally unfounded number for no reason."** M7's `question_count = min(configured, available)` design was already built to behave honestly when the question count is uncertain or the question bank is insufficient, and this design is unaffected by this conflict.
- Recommended next step: the user should personally log into the `learn.mongodb.com` registration page to see the actual listed question count, or email `certification@mongodb.com` to ask — only then can this conflict truly be resolved.

### Conflict 3: Number and Names of Domains

Different sources don't fully agree on "how many domains there are and what they're called":

- The official professional-certification page (a list shared between DBA/Developer): Philosophy and features, CRUD operations, data modeling, indexing and performance, aggregation, replication, sharding (7 items, not distinguished as DBA-specific)
- The preparation courses recommended in the 2019 forum post: MongoDB Basics, Cluster Administration, MongoDB Performance, MongoDB Security, Diagnostics & Debugging (5 courses, mapped to C100DBA, possibly an outdated scope)
- Multiple aggregated WebSearch summaries (secondhand compilations, not directly read from a page) repeatedly mention the set "Philosophy & Features, CRUD, Application Administration, Indexing and Performance, Server Administration, Replication, Sharding" (7 items)

**Conclusion**: Security, Backup & Recovery, and Monitoring/Diagnostics appear inconsistently between the "official professional-certification page" and "secondhand compilations" — it's unclear whether they're categorized as objectives under some larger domain, or whether they're genuinely not separate domains at all. This is marked `NEEDS_VERIFICATION` in [`certification-objective-map.md`](certification-objective-map.md), without picking one version and discarding the other.

---

## Summary: What This Investigation Can / Cannot Confirm

**Can confirm (backed by directly read official source text)**:
- Exam format: online, multiple choice, 90 minutes
- Exam sittings offered monthly
- Fee: $150 USD (mentioned by DataCamp, and not contradicted by other sources, though strictly speaking this was not read directly from an official page by us, so it is listed at medium confidence)
- The Study Guide does use a "Domain.Objective" numbering system (e.g. 1.4, 2.1, 3.1)
- "Sharding" is an objective explicitly present in the official Study Guide (1.4, "Identify the function of sharding")

**Cannot confirm (no direct official source text found, marked NEEDS_VERIFICATION only)**:
- The complete verbatim domain/objective/subtopic list
- The actual question count of the current exam version
- Whether there is an official passing score, and if so what it is
- The weighting of each domain
- The certification's validity period
