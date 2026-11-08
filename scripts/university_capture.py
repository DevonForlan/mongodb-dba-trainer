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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("launch"); p.add_argument("--url", default="https://learn.mongodb.com")
    sub.add_parser("tabs")
    p = sub.add_parser("inspect"); p.add_argument("--match", default="mongodb.com")
    p = sub.add_parser("capture"); p.add_argument("--match", default="mongodb.com")
    p.add_argument("--course"); p.add_argument("--unit"); p.add_argument("--lesson")
    args = ap.parse_args(argv)
    return {"launch": cmd_launch, "tabs": cmd_tabs, "inspect": cmd_inspect, "capture": cmd_capture}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
