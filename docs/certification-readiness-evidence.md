# Certification Readiness — Official Evidence Review (M15)

This document answers exactly one question: **has MongoDB publicly disclosed any rules about the passing threshold?** Before writing any readiness formula (`app/services/readiness.py`, [`readiness-model.md`](readiness-model.md)), we need to honestly lay out what official sources actually say, what they don't say, and whether different sources conflict.

**Investigation date: 2026-08-31.** This is a follow-up to [`certification-sources.md`](certification-sources.md) (M9, investigated 2026-08-26). M9's search focus was the "Domain/Objective structure," and did not specifically search for "passing score," "domain weighting," or "readiness recommendations." This investigation specifically fills in those four questions; M9's existing conclusions (exam format, the existence of the Domain.Objective numbering system, Sharding and Index-Query-Performance being the only two confirmed `exam_objective` entries) remain unchanged and are not repeated here.

## Confidence Tiers (reusing M9's four-tier classification — this is a classification scheme defined by this project, not official MongoDB terminology)

| Tier | Meaning |
|---|---|
| `CONFIRMED_OFFICIAL` | Directly confirmed by official source text (a MongoDB domain page, or a named reply from a MongoDB staff member on the official forums) |
| `OFFICIAL_BUT_AMBIGUOUS` | Touched on by an official source, but the content is incomplete, vague, or technically unreadable in full by the tools available for this investigation |
| `NOT_OFFICIALLY_SPECIFIED` | No official source could be found that specifies anything concrete about this |
| `INTERNAL_HEURISTIC` | A number this project (`app/services/readiness.py`) made up on its own, with no relation to anything official from MongoDB |

---

## Question 1: Official Passing Score

### Conclusion: `NOT_OFFICIALLY_SPECIFIED` — and specifically "officially stated as undisclosed," not "not yet found"

**Direct quote (CONFIRMED_OFFICIAL)**:

> "In keeping with certification industry best practices, MongoDB has opted not to publish exam scores or passing scores. We will continue to offer examinees a `pass/fail` result and topic-level performance percentages."
>
> — **Kushagra Kesav** (tagged as MongoDB staff), 2023-01-06, [MongoDB Developer Community Forums — "Certification Exam Passing Score"](https://www.mongodb.com/community/forums/t/certification-exam-passing-score/207210)

Another official reply corroborates the same position:

> "To protect exam security, we do not offer re-reviews of exams but we do offer a score breakdown showing performance percentages per topic area post exam."
>
> — **Carol Dibert** (tagged as MongoDB staff), 2024-04-26, [MongoDB Developer Community Forums — "What is the minimum score required to pass the mongodb associate developer certification?"](https://www.mongodb.com/community/forums/t/what-is-the-minimum-score-required-to-pass-the-mongodb-associate-developer-certification/274517)

WebSearch additionally turned up a **seemingly official** explainer page ([`10geneducation.zendesk.com` — "How are Exams Scored?"](https://10geneducation.zendesk.com/hc/en-us/articles/31457186336269-How-are-Exams-Scored), a Zendesk domain belonging to MongoDB University), but this investigation's **direct WebFetch of that page returned HTTP 403**, so the original text could not be read — only a WebSearch-generated summary is available, which describes "the passing score being determined through statistical analysis by a psychometrician, varying per exam sitting based on statistical data, with MongoDB not disclosing the actual threshold percentage." **This content is marked `OFFICIAL_BUT_AMBIGUOUS`** (the source domain is credible, but this investigation never read the verbatim original content — only a secondhand summary — which is a different evidence tier from the two prior citations, which are named staff replies that can be quoted verbatim).

### Official Source Conflict (formally recorded)

WebSearch also surfaced a large number of **mutually conflicting specific figures**, all from unofficial paid exam-dump/practice-test sites:

| Source | Claimed Passing Score | Nature |
|---|---|---|
| Udemy course page / similar aggregations | "490/600 points (80%)" | Unofficial, source unknown |
| Other secondhand aggregations | "66%" | Unofficial, source unknown |
| Other secondhand aggregations (DBA-specific) | "70% (per practice test)" | Unofficial, conflates "recommended practice-test score" with "actual exam passing score" |

**None of these figures trace back to an official source, and they conflict with each other (66% / 70% / 80%)** — directly contradicting the two official staff replies above stating that "MongoDB does not disclose the passing score." Per the user's instruction: **when official sources conflict, record it rather than picking one to treat as true** — this project **does not adopt** any of the figures above, and `app/services/readiness.py` cites **none** of 66%/70%/80% for any threshold setting.

There is also one forum comment from a user (unofficial, anonymous) that can serve as corroborating context (not evidence, just situational reference):

> User **hassan_shahata**, 2025-09-21, [MongoDB Developer Community Forums — Associate DBA exam discussion thread](https://www.mongodb.com/community/forums/t/need-help-associate-database-administrator-exam-technical-issue-scoring-concern/329091): self-reported "an overall average of 71% but still failed." This post **received no reply from any MongoDB staff member** (the thread auto-closed on 2025-11-20 due to no response within the timeout window). This is just one anonymous user's single self-reported experience, **not usable as evidence** — it only serves as weak circumstantial support for "the passing threshold may be higher than 71%," and this project will not encode this figure into any program logic.

---

## Question 2: Official Domain Weighting

### Conclusion: two parts — "domain weighting exists and is officially published" is `CONFIRMED_OFFICIAL`, but "the actual percentage figures" is `NOT_VERIFIED_BY_US` (a technical limitation, not an official non-disclosure)

**Direct quote (CONFIRMED_OFFICIAL, weighting does exist and is published)**:

> "You can see the weighting of each topic in each of our exam study guides."
>
> — **Carol Dibert** (tagged as MongoDB staff), 2024-04-26, same thread

This statement **clearly confirms**: the official Study Guide does list a weighting percentage for each domain/topic — this isn't baseless speculation.

**However**: the actual Study Guide content is hosted on `learn.mongodb.com`, a JavaScript-rendered single-page application (SPA) — this was already documented in M9 (`certification-sources.md`), and this investigation reconfirmed it **still cannot be read with the currently available tools**, yielding only the page title. In other words:

- **This investigation still could not read the actual percentage weighting for each domain of the MongoDB Associate Database Administrator exam.**
- This is not a case of "officially undisclosed" — it's "officially published, but this investigation's tools technically cannot get into that page." This is a fundamentally different situation from Question 1 (officially stated as undisclosed) and must be recorded separately, not conflated with it.

**Conclusion**: the 31 objectives in `certification_objectives.json` **do not carry a weighting field**, and none of the signal weights in `app/services/readiness.py` (Mastery 40% / Mock Exam 25% / Exposure 20% / Review Discipline 15%) **have anything to do with official domain weighting** — they are purely this project's own `INTERNAL_HEURISTIC`. If, down the line, the user can manually log into `learn.mongodb.com` and paste the actual weighting figures, this could be upgraded from `NOT_VERIFIED_BY_US` to `CONFIRMED_OFFICIAL`.

---

## Question 3: Official Readiness Recommendation

### Conclusion: `NOT_OFFICIALLY_SPECIFIED`

This investigation found no MongoDB official page or staff reply that gives any concrete recommendation or criterion for "how do you know you're ready" (e.g. "reach X% on practice questions and you're ready to sit the exam").

The only official fact that touches on "readiness" at all: **MongoDB provides topic-level performance percentages after the exam** (see the citation under Question 1) — but this is **post-exam feedback**, not a **pre-exam readiness threshold recommendation**, and the two must not be conflated. Every level in `app/services/readiness.py` (`Insufficient Evidence` / `Not Ready` / `Developing` / `Nearly Ready` / `Ready`) and its corresponding threshold is entirely `INTERNAL_HEURISTIC` — MongoDB has never published any corresponding official determination logic.

---

## Question 4: Official Minimum Practice Score

### Conclusion: `NOT_OFFICIALLY_SPECIFIED`

Search results turned up several figures ("70% on practice tests before you're ready to sit the DBA exam," "recommended 85%+ on practice tests before attempting"), all from third-party paid practice-test sites (Udemy, SkillCertPro, CertsHero, gururo, etc.) — **none of them a statement from an official MongoDB page or staff member**. These are "marketing recommendations from practice-test vendors," not official MongoDB guidance on "which tools to practice with" or "what score means you're ready."

Per project rules (see [`certification-sources.md`](certification-sources.md)), sources like Udemy/SkillCertPro/CertsHero already fall on the **disallowed list** — this section simply records that "these figures exist but conflict with each other and are all unofficial"; `readiness.py` does not adopt any of them.

---

## Summary Table

```text
Official passing score:             NOT_OFFICIALLY_SPECIFIED
  (MongoDB staff explicitly stated it is "undisclosed" — the non-disclosure policy itself is CONFIRMED_OFFICIAL)
  Conflict: third-party sources claim 66% / 70% / 80% (490/600), mutually inconsistent, none adopted

Official domain weighting:          CONFIRMED_OFFICIAL (weighting "exists and is published")
                                     but the actual percentage figures are NOT_VERIFIED_BY_US (learn.mongodb.com is technically unreadable)

Official readiness recommendation:  NOT_OFFICIALLY_SPECIFIED
  (only "post-exam" topic-level percentage feedback exists, no "pre-exam" readiness recommendation)

Official minimum practice score:    NOT_OFFICIALLY_SPECIFIED
  (all concrete figures come from unofficial practice-test vendors, mutually inconsistent, none adopted)
```

## Direct Impact on `app/services/readiness.py`

1. **Every number in `app/services/readiness.py`** (`READY_SCORE_THRESHOLD = 82`, `MIN_MOCK_FOR_READY_CEILING = 3`, the four signal weights 40/25/20/15, `CRITICAL_DOMAIN_MIN_SAMPLE = 5`, etc.) **is entirely `INTERNAL_HEURISTIC`** — none of them correspond to any official figure documented here, because no such official figure exists (Question 1 is explicitly stated as undisclosed, and Questions 3 and 4 have no official statement whatsoever).
2. **The UI/documentation must never contain** sentences like "MongoDB requires an 80% pass score" or "the official recommendation is 70% on practice tests" — doing so would misrepresent unofficial, conflicting third-party figures as official rules. The disclaimers in `readiness.html` and `readiness-model.md` must keep the wording "this is an internal learning indicator, not an official score, and not a probability of passing."
3. If the user is later able to log into `learn.mongodb.com` themselves and see the actual domain weighting, **only that part** (Question 2) has any chance of being re-verified and upgraded; Questions 1, 3, and 4 already have explicit statements from official staff, and reading the Study Guide content will not change those conclusions.
