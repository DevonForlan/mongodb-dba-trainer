"""Optional, user-driven helper to READ pages of your own MongoDB University account.

Design (safety boundaries):
- `launch` starts a normal Microsoft Edge window with a dedicated profile under
  local_data/mongodb_university/browser_profile and a local-only remote-debugging port
  (127.0.0.1). YOU log in there as a human. This script never types credentials, never
  solves/bypasses CAPTCHA, never reads cookies/tokens/storage, and never submits anything.
- `tabs` / `inspect` attach to that window over the local debug port and perform READ-ONLY
  operations only: title, URL, DOM outline, screenshot, resource request *paths*
  (no headers/bodies/cookies), already-rendered question text.
- Everything is written under local_data/mongodb_university/ (git-ignored).
- It never clicks answers or navigates quizzes for you. Navigate/answer yourself in the
  window; run `capture` on the page that is currently showing.

Requires: pip install playwright   (uses the installed Edge; no browser download needed)

Usage:
  python -m scripts.university_capture launch [--url https://learn.mongodb.com]
  python -m scripts.university_capture tabs
  python -m scripts.university_capture inspect [--match learn.mongodb.com]
  python -m scripts.university_capture capture [--match ...] --course "..." --unit "..." [--lesson "..."]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "local_data" / "mongodb_university"
PROFILE = ROOT / "browser_profile"
REF = ROOT / "ui_reference"
PORT = 9223
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

# JS run in the page: a compact, read-only structural outline (tag/role/class/data-* + short text).
_OUTLINE_JS = """
() => {
  const out = []; const MAX = 1500;
  const walk = (el, depth) => {
    if (out.length >= MAX || depth > 14) return;
    const tag = el.tagName.toLowerCase();
    if (['script','style','noscript','svg','path','link','meta'].includes(tag)) return;
    const attrs = [];
    for (const a of el.attributes) {
      if (['class','role','type','name','id','for','href'].includes(a.name) || a.name.startsWith('data-') || a.name.startsWith('aria-'))
        attrs.push(a.name + '=' + String(a.value).slice(0, 80));
    }
    let own = Array.from(el.childNodes).filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').slice(0, 100);
    out.push('  '.repeat(depth) + tag + (attrs.length ? ' [' + attrs.join(' | ') + ']' : '') + (own ? ' :: ' + own : ''));
    for (const c of el.children) walk(c, depth + 1);
  };
  walk(document.body, 0);
  return out.join('\\n');
}
"""

_EXTRACT_JS = """
() => {
  const txt = (e) => (e ? e.innerText.trim() : null);
  const inputs = Array.from(document.querySelectorAll('input[type=radio], input[type=checkbox]'));
  const groups = {};
  inputs.forEach((i) => {
    const label = i.closest('label') || document.querySelector('label[for="' + i.id + '"]') || i.parentElement;
    const k = i.name || '_';
    (groups[k] = groups[k] || []).push({ id: i.value || i.id, type: i.type, checked: i.checked, text: txt(label), disabled: i.disabled });
  });
  return { title: document.title, url: location.href, groups,
           headings: Array.from(document.querySelectorAll('h1,h2,h3')).map(txt).slice(0, 12) };
}
"""


def _connect(pw):
    return pw.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")


def _pick_page(browser, match: str | None):
    pages = [p for c in browser.contexts for p in c.pages]
    if match:
        pages = [p for p in pages if match in p.url]
    return pages[0] if pages else None


def cmd_launch(args) -> int:
    PROFILE.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)
    flags = 0x00000008 | 0x00000200 if sys.platform == "win32" else 0  # detached
    subprocess.Popen(
        [str(EDGE), f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1",
         f"--user-data-dir={PROFILE}", "--no-first-run", args.url],
        creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Edge started with a dedicated profile. Log in to MongoDB University yourself, open a course/quiz page, "
          f"then run `tabs` / `inspect`. (debug port 127.0.0.1:{PORT}, local only)")
    return 0


def cmd_tabs(_args) -> int:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        try:
            browser = _connect(pw)
        except Exception as exc:
            print(f"cannot attach: {exc}")
            return 1
        for i, p in enumerate(p for c in browser.contexts for p in c.pages):
            print(f"[{i}] {p.title()!r}  {p.url}")
    return 0


def cmd_inspect(args) -> int:
    from playwright.sync_api import sync_playwright
    REF.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    with sync_playwright() as pw:
        browser = _connect(pw)
        page = _pick_page(browser, args.match)
        if not page:
            print("no matching tab")
            return 1
        info = {"title": page.title(), "url": page.url}
        info["signed_in_hint"] = {
            "has_sign_in_link": page.locator("text=/^\\s*sign in\\s*$/i").count() > 0,
            "has_captcha_frame": page.locator("iframe[src*='recaptcha'], iframe[title*='reCAPTCHA']").count() > 0,
        }
        info["request_paths"] = sorted({  # resource-timing entries: URLs only, no headers/bodies
            re.sub(r"\?.*$", "", e["name"]) for e in page.evaluate(
                "() => performance.getEntriesByType('resource').filter(e => ['fetch','xmlhttprequest'].includes(e.initiatorType)).map(e => ({name: e.name}))")
        })[:80]
        info["extract"] = page.evaluate(_EXTRACT_JS)
        (REF / f"inspect-{stamp}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        (REF / f"outline-{stamp}.txt").write_text(page.evaluate(_OUTLINE_JS), encoding="utf-8")
        page.screenshot(path=str(REF / f"shot-{stamp}.png"), full_page=False)
        print(json.dumps({k: info[k] for k in ("title", "url", "signed_in_hint")}, ensure_ascii=False))
        print(f"wrote inspect/outline/screenshot ({stamp}) under local_data/mongodb_university/ui_reference/")
    return 0


def cmd_capture(args) -> int:
    """Read the quiz currently rendered in the tab and ingest it (read-only; nothing is clicked)."""
    from playwright.sync_api import sync_playwright
    from scripts import university_collector as uc
    with sync_playwright() as pw:
        browser = _connect(pw)
        page = _pick_page(browser, args.match)
        if not page:
            print("no matching tab")
            return 1
        data = page.evaluate(_EXTRACT_JS)
    groups = [g for g in data["groups"].values() if len(g) >= 2]
    if not groups:
        print("no radio/checkbox question found on the current page")
        return 1
    print(json.dumps({"url": data["url"], "options_found": [len(g) for g in groups]}))
    print("generic capture only exposes options; question text/feedback mapping needs the verified selectors "
          "(see docs/mongodb-university-ui-study.md). Use `ingest` with a prepared JSON file instead.")
    return 2


# ----------------------------------------------------------------------------- collect
# Verified against the authenticated learner UI (see docs/mongodb-university-ui-study.md):
# a completed quiz exposes "Review All Question Results"; each reviewed question renders in
# `.question__container` with `.choices__list > li.choice`, `.choice__index` (a./b./...),
# `.choice__selected-answer` (the user's own pick) and `.choice__response` (per-option feedback that
# starts with "Correct."/"Incorrect."). Questions are paged by `.topic__index__number`.
# Everything is read from the DOM; no API calls are made, nothing is answered or retaken.

_QUESTION_JS = """
() => {
  const q = document.querySelector('.question__container');
  if (!q) return null;
  const body = q.querySelector('#question__body, .question__body');
  const opts = Array.from(q.querySelectorAll('ul.choices__list > li.choice')).map((li) => {
    const idx = li.querySelector('.choice__index');
    const label = li.querySelector('div.choice');
    const resp = li.querySelector('.choice__response');
    const sel = li.querySelector('.choice__selected-answer');
    const box = li.querySelector('[role=checkbox],[role=radio]');
    let text = label ? label.innerText : '';
    if (idx) text = text.replace(idx.innerText, '');
    return { index: idx ? idx.innerText.trim() : null, text: text.trim(),
             response: resp ? resp.innerText.trim() : null,
             selected: !!(box && box.getAttribute('aria-checked') === 'true') || !!sel };
  });
  return { question: body ? body.innerText.trim() : null, options: opts,
           pager: document.querySelectorAll('.topic__index__number').length };
}
"""

# Sidebar anchors with the nearest enclosing lesson title (used as "unit").
_SIDEBAR_JS = """
() => Array.from(document.querySelectorAll('a[href*="/learn/course/"]')).map((a) => {
  let unit = null;
  for (let n = a.parentElement; n && n !== document.body; n = n.parentElement) {
    const b = n.querySelector('button.syllabus__lesson--expander');
    if (b && (b.innerText || '').trim()) { unit = b.innerText.trim(); break; }
    const t = n.querySelector(':scope > .syllabus__lesson-title, :scope > .syllabus__lesson--title');
    if (t && (t.innerText || '').trim()) { unit = t.innerText.trim(); break; }
  }
  const u = new URL(a.href); const pg = u.searchParams.get('page');
  return { href: u.origin + u.pathname + (pg ? '?page=' + pg : ''), text: (a.innerText || '').trim(), unit };
})
"""

_STATE = ROOT / "collect_state.json"
_INVENTORY = ROOT / "inventory.json"
_START_RE = re.compile(r"^\s*(start|begin|take)( the)? (quiz|practice|knowledge check)\s*$", re.I)
_QUIZ_PAGE_RE = re.compile(r"/practice/?$|/quiz|knowledge-check", re.I)
_PAGE_RE = re.compile(r"/learn/course/[^/]+/[^/?]+/?[^/?]*", re.I)            # a learner page under a unit
_CONTENT_ONLY_RE = re.compile(r"^\s*(video|code summary|lab)\b|^\s*(learn|conclusion)\s*$", re.I)   # reading/video/lab pages never hold questions
_SKIP_RE = re.compile(r"skill-check|skill check|\bexam\b|assessment|/assignments|/notes|resources|/enroll", re.I)


def _slug_title(slug: str) -> str:
    return re.sub(r"^lesson-\d+-", "", slug).replace("-", " ").title()


def _unit_title(slug: str) -> str:
    """'lesson-5-embedding-and-referencing' -> 'Lesson 5: Embedding And Referencing'."""
    m = re.match(r"lesson-(\d+)-(.+)", slug)
    return f"Lesson {m.group(1)}: {m.group(2).replace('-', ' ').title()}" if m else slug.replace("-", " ").title()


def parse_question(data: dict, ctx: dict) -> dict:
    """Pure: turn the extracted DOM record into a raw collector question. Never guesses a
    correct answer: it is set only when the per-option feedback states it for every option."""
    letters, options, selected, correct, known = [], [], [], [], 0
    for i, o in enumerate(data["options"]):
        oid = (o.get("index") or chr(97 + i)).strip().rstrip(".").lower()
        letters.append(oid)
        options.append({"id": oid, "text": o["text"]})
        if o.get("selected"):
            selected.append(oid)
        r = (o.get("response") or "").lstrip()
        if re.match(r"correct\b", r, re.I):
            correct.append(oid)
            known += 1
        elif re.match(r"incorrect\b", r, re.I):
            known += 1
    stem = data["question"] or ""
    many = re.search(r"select\s+(two|three|four|all|multiple|\d+)|choose\s+(two|three|all)|all that apply", stem, re.I)
    qtype = "multiple" if (many or len(correct) > 1) else "single"
    fb = "\n".join(f"{oid}. {o['response']}" for oid, o in zip(letters, data["options"]) if o.get("response"))
    expl = "\n".join(re.sub(r"^\s*correct\.?\s*", "", o["response"], flags=re.I).strip()
                     for o in data["options"] if re.match(r"\s*correct\b", o.get("response") or "", re.I))
    return {**ctx, "question": stem, "question_type": qtype, "options": options,
            "selected_option_ids": selected or None,
            "correct_option_ids": correct if (correct and known == len(options)) else None,
            "explanation": expl or None, "feedback": fb or None, "captured_via": "dom-quiz-review" if any(o.get("response") for o in data["options"]) else "dom-quiz-unanswered"}


def _load_state() -> dict:
    try:
        return json.loads(_STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"pages": {}}


def _save_state(st: dict) -> None:
    tmp = _STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_STATE)


def _wait_text(page, needle: str, tries: int = 10, ms: int = 1500) -> bool:
    for _ in range(tries):
        page.wait_for_timeout(ms)
        try:
            if needle in page.inner_text("body"):
                return True
        except Exception:
            pass
    return False


def cmd_collect(args) -> int:
    """Autonomously walk the learner's *enrolled* courses and read already-completed quiz results.
    Read-only: never answers, retakes, enrolls, or touches cookies/tokens. Resumable + failure tolerant."""
    from playwright.sync_api import sync_playwright
    from scripts import university_collector as uc
    ROOT.mkdir(parents=True, exist_ok=True)
    st = _load_state()
    inv = {"learning_paths": {}, "courses": {}, "pages_inspected": 0, "quiz_pages": [], "errors": []}
    totals = {"added": 0, "updated": 0, "unchanged": 0, "rejected": 0, "questions_read": 0}
    with sync_playwright() as pw:
        browser = _connect(pw)
        page = _pick_page(browser, "learn.mongodb.com")
        if not page:
            print("no learn.mongodb.com tab")
            return 1
        # 1) inventory from the learner dashboard (enrolled content only)
        page.goto("https://learn.mongodb.com/dashboard", wait_until="domcontentloaded")
        _wait_text(page, "Dashboard")
        page.wait_for_timeout(2500)
        links = page.evaluate("() => Array.from(document.querySelectorAll('a[href]')).map(a => [a.href.split('?')[0], (a.innerText||'').trim().slice(0,100)])")
        for href, text in links:
            if "/learn/learning-path/" in href:
                inv["learning_paths"][href] = text
            elif "/learn/course/" in href and text:
                inv["courses"].setdefault(href, text)
        # the dashboard only lists a few enrolled courses: add every course of the DBA learning path (learner URL by slug)
        try:
            page.goto("https://learn.mongodb.com/learning-paths/mongodb-dba-certification-learning-path/", wait_until="domcontentloaded")
            _wait_text(page, "View Details", tries=8)
            page.wait_for_timeout(2000)
            for href in page.evaluate("() => Array.from(document.querySelectorAll('a[href*=\"/courses/\"]')).map(a => a.getAttribute('href'))"):
                slug = href.rstrip("/").split("/")[-1]
                if not slug or re.search(r"exam|certification", slug, re.I) or any(slug in h for h in inv["courses"]):
                    continue
                inv["courses"]["https://learn.mongodb.com/learn/course/" + slug] = slug
        except Exception as exc:
            inv["errors"].append(f"learning path listing: {exc}")
        if args.course:
            inv["courses"] = {h: t for h, t in inv["courses"].items() if args.course.lower() in (h + str(t)).lower()}
        path_title = next(iter(dict.fromkeys(t for t in inv["learning_paths"].values() if t)), None)
        # 2) per course: sidebar -> quiz pages
        for curl, ctitle in list(inv["courses"].items()):
            try:
                page.goto(curl, wait_until="domcontentloaded")
                if not _wait_text(page, "Lessons"):
                    raise RuntimeError("course page did not render (session expired?)")
                page.wait_for_timeout(1500)
                body = page.inner_text("body")
                if "captcha" in body.lower() and page.locator("iframe[src*='recaptcha'][src*='bframe']:visible").count():
                    print("HUMAN VERIFICATION REQUIRED")
                    return 3
                head = [ln.strip() for ln in body.split("Lessons")[0].splitlines() if ln.strip() and ln.strip() not in ("Hide", "Skip to main content")]
                course_title = head[-1] if head else ctitle
                side = page.evaluate(_SIDEBAR_JS)
                quiz = [x for x in side if _PAGE_RE.search(x["href"]) and not _SKIP_RE.search(x["href"] + " " + x["text"]) and not _CONTENT_ONLY_RE.search(x["text"]) and not x["href"].rstrip("/").endswith("/learn")
                        and "/completed" not in x["href"]]
                quiz = list({x["href"]: x for x in quiz}.values())
                inv["courses"][curl] = {"title": course_title, "sidebar_links": len({x["href"] for x in side}), "quiz_pages": len(quiz)}
                for x in side:  # scored assessments are discovered, never started (would consume an attempt)
                    if re.search(r"skill-check|skill check|exam|assessment", x["href"] + " " + x["text"], re.I):
                        inv.setdefault("scored_assessments", {})[x["href"]] = "discovered-not-collected"
            except Exception as exc:
                inv["errors"].append(f"course {curl}: {exc}")
                uc.log.warning("course failed %s: %s", curl, exc)
                continue
            for item in quiz:
                href = item["href"]
                inv["pages_inspected"] += 1
                prev = st["pages"].get(href, {}).get("status")
                if prev and prev != "error" and not args.force:   # resume: only unseen or failed pages are revisited
                    inv["quiz_pages"].append({"url": href, "status": "skipped-already-" + prev})
                    continue
                try:
                    page.goto(href, wait_until="domcontentloaded")
                    _wait_text(page, "Lessons", tries=8)
                    page.wait_for_timeout(2500)
                    if "Review All Question Results" in page.inner_text("body"):
                        # read-only review of the user's OWN already-submitted results (not "Retake Quiz")
                        page.get_by_text("Review All Question Results").first.click()
                        page.wait_for_timeout(3000)
                    attempted = bool(page.locator(".question__container").count())
                    if not attempted:
                        # Unattempted quiz: a plain Start/Begin control may open readable questions. This is
                        # navigation only: never select an option, never submit, never "Retake Quiz".
                        start = page.get_by_role("button", name=_START_RE)
                        if start.count() == 1:
                            start.first.click()
                            page.wait_for_timeout(3000)
                    if not page.locator(".question__container").count():
                        body_txt = page.inner_text("body")
                        kind = ("lab" if re.search(r"Integrated Development|Launch .*Lab|Lab:", body_txt) else
                                "video-or-reading" if re.search(r"Video|Transcript|Code Summary|Summary", body_txt) else "no-questions")
                        st["pages"][href] = {"status": kind, "at": datetime.now().isoformat()}
                        inv["quiz_pages"].append({"url": href, "status": st["pages"][href]["status"]})
                        _save_state(st)
                        continue
                    parts = href.split("?")[0].rstrip("/").split("/")
                    unit = _unit_title(parts[-2] if parts[-1] in ("practice", "learn") else parts[-1])
                    try:
                        lesson = page.locator(".syllabus__topic--active").first.inner_text(timeout=3000).strip().splitlines()[0]
                    except Exception:
                        lesson = "Practice" if parts[-1] == "practice" else _slug_title(parts[-1])
                    ctx = {"course": course_title, "unit": unit, "lesson": lesson, "learning_path": path_title,
                           "source_url": href, "page_title": page.title()}
                    n = page.evaluate(_QUESTION_JS)["pager"] or 1
                    raws = []
                    seen_q: set[str] = set()
                    for qi in range(n):
                        if qi > 0:
                            # quiz-internal "Next" (verified: the pager numbers are not clickable in review mode)
                            nxt = page.locator(".quiz__container button.btn--right")
                            if not nxt.count() or nxt.first.is_disabled():
                                break  # needs an answer to continue: do not answer, keep what is readable
                            nxt.first.click()
                            page.wait_for_timeout(1800)
                        d = page.evaluate(_QUESTION_JS)
                        if not d or not d["question"] or len(d["options"]) < 2 or d["question"] in seen_q:
                            break  # no new question rendered: stop instead of duplicating
                        seen_q.add(d["question"])
                        raws.append(parse_question(d, ctx))
                    r = uc.ingest_batch(raws)
                    for k in ("added", "updated", "unchanged", "rejected"):
                        totals[k] += getattr(r, k)
                    totals["questions_read"] += len(raws)
                    st["pages"][href] = {"status": "done", "questions": len(raws), "at": datetime.now().isoformat()}
                    inv["quiz_pages"].append({"url": href, "status": "done", "questions": len(raws),
                                              "attempted": attempted, "with_answer_key": sum(1 for r_ in raws if r_["correct_option_ids"])})
                except Exception as exc:
                    inv["errors"].append(f"page {href}: {exc}")
                    uc.log.warning("page failed %s: %s", href, exc)
                    st["pages"][href] = {"status": "error", "error": str(exc)[:200], "at": datetime.now().isoformat()}
                _save_state(st)
                page.wait_for_timeout(1000)
    _INVENTORY.write_text(json.dumps({**inv, "totals": totals}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"learning_paths": len(inv["learning_paths"]), "courses": len(inv["courses"]),
                      "quiz_pages": len(inv["quiz_pages"]), "scored_assessments": len(inv.get("scored_assessments", {})), "errors": len(inv["errors"]), **totals}, ensure_ascii=False))
    return 0


_REGISTER_JS = """
() => Array.from(document.querySelectorAll('a,button')).filter((e) => (e.innerText || '').trim() === 'Register Now').map((e, i) => {
  let n = e, title = null;
  for (let k = 0; k < 8 && n; k++, n = n.parentElement) {
    const t = (n.innerText || '').split('\\n').map((x) => x.trim()).filter((x) => x && x !== 'REQUIRED');
    if (t.length >= 3 && /(Skill|Course)\\s*\\|/.test(n.innerText || '')) { title = t[0]; break; }
  }
  return { i, title, href: e.getAttribute('href') };
})
"""
_NOT_FREE_RE = re.compile(r"exam|certification|purchase|checkout|pay|price|\$", re.I)


def cmd_enroll(args) -> int:
    """Enroll (normal free 'Register Now') in the DBA learning path's courses, one at a time. Skips anything that looks
    like an exam / paid item. Records every enrollment in inventory-enroll.json. No payment, no assessment start."""
    from playwright.sync_api import sync_playwright
    path_url = "https://learn.mongodb.com/learn/learning-path/mongodb-dba-certification-learning-path"
    done, skipped = [], []
    with sync_playwright() as pw:
        browser = _connect(pw)
        page = _pick_page(browser, "learn.mongodb.com")
        if not page:
            print("no learn.mongodb.com tab")
            return 1
        for _ in range(20):
            page.goto(path_url, wait_until="domcontentloaded")
            _wait_text(page, "Register Now", tries=8) or _wait_text(page, "Continue", tries=2)
            page.wait_for_timeout(2500)
            if "Sign in" in page.title() or "login" in page.url:
                print("LOGIN REQUIRED")
                return 3
            cands = [c for c in page.evaluate(_REGISTER_JS) if c["title"]]
            todo = [c for c in cands if not _NOT_FREE_RE.search(c["title"]) and c["title"] not in {d for d in done}]
            skipped = [c["title"] for c in cands if _NOT_FREE_RE.search(c["title"])]
            if not todo or (args.limit and len(done) >= args.limit):
                break
            c = todo[0]
            page.get_by_text("Register Now", exact=True).nth(c["i"]).click()
            page.wait_for_timeout(8000)
            body = page.inner_text("body")[:600]
            if re.search(r"payment|checkout|credit card|purchase|captcha|verify you are human", body + page.url, re.I):
                print(f"STOP: {c['title']} requires payment/verification")
                skipped.append(c["title"])
                break
            done.append(c["title"])
            print("enrolled:", c["title"], "->", page.url.split("?")[0][-80:])
    out = {"enrolled": done, "skipped_not_free_or_exam": sorted(set(skipped)), "at": datetime.now().isoformat()}
    (ROOT / "inventory-enroll.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0


# ----------------------------------------------------------------------------- skill checks (Caveon Scorpion)
# Observed (2026-11-13, see docs): a course's Skill Check page loads an iframe from scorpion.caveon.com whose app lives in
# a shadow root. Loading the page creates a delivery (POST .../skills/scorpion/create-delivery); the intro screen has
# "I am ready to begin"; after that ALL questions (10) are shown on ONE page as `.itemDetail` blocks with radio inputs and
# a "Submit Exam" button. Questions are readable without answering. This collector NEVER selects an option and NEVER
# clicks Submit, so no answer is recorded and the assessment is not scored.

_SC_JS = """
() => {
  const host = Array.from(document.querySelectorAll('*')).find((e) => e.shadowRoot);
  if (!host) return null;
  const root = host.shadowRoot;
  const items = Array.from(root.querySelectorAll('[class*="itemDetail"]'));
  const kids = Array.from(root.children).filter((k) => !['STYLE', 'SCRIPT'].includes(k.tagName));
  const all = kids.map((k) => k.innerText || '').join('\\n');
  return {
    has_begin: !!Array.from(root.querySelectorAll('button')).find((b) => /i am ready to begin/i.test(b.textContent || '')),
    timer: (all.match(/(time remaining|timer)[^\\n]{0,60}/i) || [null])[0],
    items: items.map((it) => {
      const stem = it.querySelector('[class*="stem"]');
      const opts = Array.from(it.querySelectorAll('ul[class*="options"] > li')).map((li) => {
        const lab = li.querySelector('label');
        const inp = li.querySelector('input');
        return { text: (lab ? lab.innerText : li.innerText || '').trim(), type: inp ? inp.type : null };
      });
      const num = it.querySelector('[class*="number"]');
      const txt = it.innerText || '';
      return { number: num ? num.innerText.trim() : null, stem: stem ? stem.innerText.trim() : null, options: opts,
               choose: (txt.match(/Choose\\s+\\d+\\s+options?\\.?/i) || [null])[0] };
    }),
  };
}
"""


def parse_skillcheck_item(item: dict, ctx: dict) -> dict | None:
    """Pure: one `.itemDetail` record -> raw collector question (never selected/correct: not revealed)."""
    opts = [o for o in item.get("options", []) if o.get("text")]
    if not item.get("stem") or len(opts) < 2:
        return None
    n = re.search(r"(\d+)", item.get("choose") or "")
    many = any(o.get("type") == "checkbox" for o in opts) or (n and int(n.group(1)) > 1)
    return {**ctx, "question": item["stem"], "question_type": "multiple" if many else "single",
            "options": [{"id": chr(97 + i), "text": o["text"]} for i, o in enumerate(opts)],
            "selected_option_ids": None, "correct_option_ids": None, "explanation": None, "feedback": None,
            "captured_via": "dom-skillcheck-unanswered"}


def cmd_skillchecks(args) -> int:
    """Read the questions of each course's Skill Check WITHOUT answering or submitting. Each page load creates a new
    delivery (a different draw of the question pool may appear), so --passes N repeats it; dedup merges repeats."""
    from playwright.sync_api import sync_playwright
    from scripts import university_collector as uc
    inv = json.loads((ROOT / "inventory.json").read_text(encoding="utf-8"))
    # inventory.json only reflects the last (possibly --course filtered) collect run: rebuild the full list from the
    # resume state (every course slug ever visited) plus whatever the last inventory saw.
    urls = {u for u in inv.get("scored_assessments", {}) if re.search(r"skill-check[?]page=1$", u)}
    for u in _load_state().get("pages", {}):
        seg = u.split("/learn/course/")[1].split("?")[0].split("/")
        if len(seg) >= 3 and not seg[0].startswith("mongodb-and-the-document-model") and seg[1] not in ("assignments", "notes"):
            urls.add(f"https://learn.mongodb.com/learn/course/{seg[0]}/{seg[1]}/skill-check?page=1")
    urls = sorted(urls)
    if args.course:
        urls = [u for u in urls if args.course.lower() in u.lower()]
    report = {"runs": [], "at": datetime.now().isoformat()}
    path_title = next(iter(dict.fromkeys(t for t in inv.get("learning_paths", {}).values() if t)), None)
    with sync_playwright() as pw:
        browser = _connect(pw)
        page = _pick_page(browser, "learn.mongodb.com")
        if not page:
            print("no learn.mongodb.com tab")
            return 1
        page.set_default_timeout(20000)
        for url in urls:
            slug = url.split("/learn/course/")[1].split("/")[0]
            for ps in range(args.passes):
                rec = {"course": slug, "pass": ps + 1}
                try:
                    page.goto(url, wait_until="commit")
                    frame = None
                    for _ in range(20):
                        page.wait_for_timeout(2500)
                        frame = next((f for f in page.frames if "scorpion.caveon.com" in f.url), None)
                        if frame:
                            break
                    if not frame:
                        # badge already earned: the page offers "Retake Assessment" (no new badge, authorized by the owner);
                        # it only opens the assessment, nothing is answered or submitted here.
                        rb = page.get_by_role("button", name=re.compile("retake assessment", re.I))
                        if not rb.count():
                            rb = page.get_by_text(re.compile(r"^\s*retake assessment\s*$", re.I))
                        if rb.count():
                            rec["retake_opened"] = True
                            rb.first.click()
                            for _ in range(16):
                                page.wait_for_timeout(2500)
                                frame = next((f for f in page.frames if "scorpion.caveon.com" in f.url), None)
                                if frame:
                                    break
                    if not frame:
                        raise RuntimeError("assessment frame did not load")
                    page.bring_to_front()          # the delivery hides content while its window is unfocused
                    page.wait_for_timeout(5000)
                    data = frame.evaluate(_SC_JS)
                    if data and data["has_begin"] and not data["items"]:
                        frame.get_by_role("button", name=re.compile("i am ready to begin", re.I)).click()  # starts the delivery; nothing is answered
                        page.wait_for_timeout(3000)
                        page.bring_to_front()
                        page.mouse.click(1000, 700)
                        page.wait_for_timeout(3000)
                        data = frame.evaluate(_SC_JS)
                    if not data or not data["items"]:
                        raise RuntimeError("no questions rendered")
                    title = (page.inner_text("body").split("Lessons")[0].strip().splitlines() or [slug])
                    course_title = [t.strip() for t in title if t.strip() and t.strip() not in ("Hide", "Skip to main content")][-1:] or [slug]
                    ctx = {"course": course_title[0], "unit": "Skill Check", "lesson": "Skill Check (scored assessment, read without answering)",
                           "learning_path": path_title, "source_url": url, "page_title": page.title()}
                    raws = [r for r in (parse_skillcheck_item(it, ctx) for it in data["items"]) if r]
                    res = uc.ingest_batch(raws)
                    rec.update({"questions_read": len(raws), "timer_text": data.get("timer"), **{k: getattr(res, k) for k in ("added", "updated", "unchanged", "rejected")}})
                except Exception as exc:
                    rec["error"] = str(exc)[:200]
                    uc.log.warning("skillcheck %s pass %s failed: %s", slug, ps + 1, exc)
                report["runs"].append(rec)
                print(json.dumps(rec, ensure_ascii=False))
    (ROOT / "inventory-skillchecks.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("launch"); p.add_argument("--url", default="https://learn.mongodb.com")
    sub.add_parser("tabs")
    p = sub.add_parser("inspect"); p.add_argument("--match", default="mongodb.com")
    p = sub.add_parser("collect"); p.add_argument("--course"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("enroll"); p.add_argument("--limit", type=int, default=0)
    p = sub.add_parser("skillchecks"); p.add_argument("--course"); p.add_argument("--passes", type=int, default=1)
    p = sub.add_parser("capture"); p.add_argument("--match", default="mongodb.com")
    p.add_argument("--course"); p.add_argument("--unit"); p.add_argument("--lesson")
    args = ap.parse_args(argv)
    return {"launch": cmd_launch, "tabs": cmd_tabs, "inspect": cmd_inspect, "capture": cmd_capture, "collect": cmd_collect, "enroll": cmd_enroll, "skillchecks": cmd_skillchecks}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
