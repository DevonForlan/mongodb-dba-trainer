#!/usr/bin/env python3
"""cc-live-sync: continuously mirror the *visible* Claude Code session record to a git repo, redacted.

Sources (read-only): Claude Code session JSONL (~/.claude/projects/<slug>/<session>.jsonl),
subagent JSONL (<session>/subagents/agent-*.jsonl) and background task output files
(<tmp>/claude/<id>/<session>/tasks/b*.output).

Only whitelisted, user-visible event kinds are exported: user prompts / queued messages,
assistant text, tool calls, tool results (stdout/stderr), system notices (turn duration,
compaction, recap), task notifications, subagent hand-backs and background task output.
Never exported: thinking blocks, API request records, credentials/account records,
system prompts / reminders / attachments.

Usage:
  cc_live_sync.py run            # daemon loop (single instance, lock + heartbeat)
  cc_live_sync.py once           # one sync cycle (incl. push)
  cc_live_sync.py once --no-push # build/commit locally only
  cc_live_sync.py flush          # ask the running daemon to sync now
  cc_live_sync.py status         # print state summary as JSON
Config: <home>/config.json (CC_LIVE_HOME env overrides <home>, default ~/.cc-live-sync).
Stdlib only. Python 3.9+.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

HOME = os.environ.get("CC_LIVE_HOME") or os.path.join(os.path.expanduser("~"), ".cc-live-sync")
VERSION = "1.0.0"
PART_MAX_BYTES = 300_000
EVENT_MAX_CHARS = 60_000
PRIVATE_SHORT_KEEP = 600
UTC = dt.timezone.utc
TPE = dt.timezone(dt.timedelta(hours=8))


# ----------------------------------------------------------------- utilities
def now_utc():
    return dt.datetime.now(UTC)


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def p(*parts):
    return os.path.join(HOME, *parts)


def log(msg):
    os.makedirs(p("logs"), exist_ok=True)
    line = f"{iso(now_utc())} {msg}\n"
    with open(p("logs", "sync.log"), "a", encoding="utf-8") as f:
        f.write(line)


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    for i in range(20):  # Windows: AV / indexer may hold the target briefly
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.1 * (i + 1))
    os.replace(tmp, path)


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def load_config():
    cfg = load_json(p("config.json"), None)
    if cfg is None:
        raise SystemExit(f"missing config: {p('config.json')}")
    cfg.setdefault("branch", "master")
    cfg.setdefault("out_subdir", "docs/cc-live")
    cfg.setdefault("interval_sec", 45)
    cfg.setdefault("push", True)
    cfg.setdefault("commit_trailer", "")
    cfg.setdefault("redact", {})
    return cfg


# ----------------------------------------------------------------- redaction
class Redactor:
    QUERY_KEEP = {"page", "replicaset", "directconnection", "authsource", "tls", "retrywrites", "w",
                  "readpreference", "q", "tab", "per_page", "state", "ref", "ssl", "authmechanism",
                  "maxstalenessseconds", "readconcernlevel", "journal", "wtimeoutms", "appname"}

    def __init__(self, rcfg):
        self.counts = {}
        self.path_rules = []
        for real, ph in rcfg.get("path_prefixes", []):
            self.path_rules.append((self._path_regex(real), ph))
        self.terms = []
        for t, ph in rcfg.get("terms", []):
            pat = re.escape(t)
            if re.fullmatch(r"[A-Za-z0-9]+", t):  # ASCII word: do not match inside hashes/identifiers
                pat = r"(?<![A-Za-z0-9])" + pat + r"(?![A-Za-z0-9])"
            self.terms.append((re.compile(pat, re.I), ph))
        self.private_markers = [m.lower() for m in rcfg.get("private_markers", [])]
        self.private_allow = [m.lower() for m in rcfg.get("private_allow", [])]
        self.dir_name_redact = [self._path_regex(d) for d in rcfg.get("redact_filenames_under", [])]
        self.forbidden_keys = {}
        self.forbidden_loaded_at = 0
        self.forbidden_sources = rcfg.get("forbidden_sources", [])
        self.secret_rules = [
            ("pem", re.compile(r"-----BEGIN [A-Z0-9 ]+-----.*?(-----END [A-Z0-9 ]+-----|$)", re.S)),
            ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
            ("github-token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
            ("api-key", re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abprs]-[A-Za-z0-9-]{10,})\b")),
            ("auth-header", re.compile(r"(?i)\b(authorization|x-api-key|api[_-]?key|access[_-]?token|secret[_-]?key|client[_-]?secret)(\s*[:=]\s*|\"\s*:\s*\")(bearer\s+)?[^\s\"',;]{6,}")),
            ("password", re.compile(r"(?i)\b(pwd|password|passwd|passphrase)(\"?\s*[:=]\s*)(\"[^\"\n]{1,200}\"|'[^'\n]{1,200}'|[^\s,;\"'}]{4,})")),
            ("uri-password", re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://[^\s:/@\"']+):([^\s@/\"']+)@")),
            ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
        ]
        self.url_re = re.compile(r"https?://[^\s\"'<>)\]`]+")
        self.entropy_re = re.compile(r"(?<![A-Za-z0-9_+=-])[A-Za-z0-9_+=-]{40,}(?![A-Za-z0-9_+=-])")

    @staticmethod
    def _path_regex(real):
        real = real.replace("\\", "/").rstrip("/")
        m = re.match(r"^([A-Za-z]):/(.*)$", real)
        segs = (m.group(2) if m else real.lstrip("/")).split("/")
        body = r"[\\/]+".join(re.escape(s) for s in segs if s)
        if m:
            drive = m.group(1)
            head = rf"(?:{drive}:[\\/]+|/{drive.lower()}/|/{drive.upper()}/|{drive.lower()}:[\\/]+)"
        else:
            head = r"[\\/]+"
        return re.compile(head + body, re.I)

    def _bump(self, k, n=1):
        if n:
            self.counts[k] = self.counts.get(k, 0) + n

    # forbidden corpus (private course/question/textbook text) -----------
    @staticmethod
    def _norm(s):
        return re.sub(r"\s+", " ", s).strip()

    def refresh_forbidden(self, force=False):
        if not force and time.time() - self.forbidden_loaded_at < 600:
            return
        keys = {}
        for spec in self.forbidden_sources:
            kind, pattern = spec["kind"], spec["glob"]
            for f in glob.glob(pattern, recursive=True):
                try:
                    if kind == "question_json":
                        data = json.load(open(f, encoding="utf-8"))
                        items = data.get("items", data) if isinstance(data, dict) else data
                        for it in items if isinstance(items, list) else []:
                            texts = [it.get("question", "")] + [o.get("text", "") if isinstance(o, dict) else str(o) for o in it.get("options", [])]
                            for t in texts:
                                t = self._norm(t)
                                if len(t) >= 40:
                                    keys[t[:30]] = 1
                    elif kind == "json_strings":
                        def walk(o):
                            if isinstance(o, str):
                                t = self._norm(o)
                                if len(t) >= 40:
                                    keys[t[:30]] = 1
                            elif isinstance(o, dict):
                                for v in o.values():
                                    walk(v)
                            elif isinstance(o, list):
                                for v in o:
                                    walk(v)
                        walk(json.load(open(f, encoding="utf-8")))
                    else:  # text lines
                        for line in open(f, encoding="utf-8", errors="ignore"):
                            t = self._norm(line)
                            if len(t) >= 60 and not t.startswith(("http", "|", "#", "```", "- [", "> ")):
                                keys[t[:30]] = 1
                except Exception as e:  # pragma: no cover
                    log(f"forbidden load error {f}: {e}")
        self.forbidden_keys = keys
        self.forbidden_loaded_at = time.time()

    def contains_forbidden(self, text):
        if not self.forbidden_keys or not text:
            return False
        t = self._norm(text)
        keys = self.forbidden_keys
        for i in range(0, max(0, len(t) - 29)):
            if t[i:i + 30] in keys:
                return True
        return False

    def is_private_ref(self, text):
        if not text:
            return False
        s = text.replace("\\\\", "/").replace("\\", "/").lower()
        for a in self.private_allow:
            s = re.sub(r"\S*" + re.escape(a) + r"\S*", " ", s)
        return any(m in s for m in self.private_markers)

    # main entry -----------------------------------------------------------
    def text(self, s):
        if not s:
            return s
        for name, rx in self.secret_rules:
            if name == "password":
                s, n = rx.subn(lambda m: m.group(1) + m.group(2) + "[REDACTED:password]", s)
            elif name == "uri-password":
                s, n = rx.subn(lambda m: m.group(1) + ":[REDACTED:password]@", s)
            elif name == "auth-header":
                s, n = rx.subn(lambda m: m.group(1) + m.group(2) + "[REDACTED:secret]", s)
            else:
                s, n = rx.subn(f"[REDACTED:{name}]", s)
            self._bump(name, n)
        s = self.url_re.sub(self._url, s)
        for rx in self.dir_name_redact:
            s, n = re.subn(rx.pattern + r"[\\/]+[^\\/\n\"'|`]+", lambda m: m.group(0)[: m.group(0).rfind(m.group(0).split("/")[-1].split("\\")[-1])] + "[REDACTED:filename]", s, flags=re.I)
            self._bump("private-filename", n)
        for rx, ph in self.path_rules:
            s, n = rx.subn(ph.replace("\\", "\\\\"), s)
            self._bump("path", n)
        for rx, ph in self.terms:
            s, n = rx.subn(ph, s)
            self._bump("term", n)
        s, n = self.entropy_re.subn(self._entropy, s)
        return s

    def _url(self, m):
        url = m.group(0)
        try:
            u = urllib.parse.urlsplit(url)
        except ValueError:
            return url
        if not u.query and "@" not in u.netloc:
            return url
        netloc = u.netloc
        if "@" in netloc:
            netloc = "[REDACTED:userinfo]@" + netloc.split("@", 1)[1]
            self._bump("url-userinfo")
        q = []
        for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True):
            if k.lower() in self.QUERY_KEEP:
                q.append(f"{k}={v}")
            else:
                q.append(f"{k}=[REDACTED]")
                self._bump("url-param")
        return urllib.parse.urlunsplit((u.scheme, netloc, u.path, "&".join(q), u.fragment))

    def _entropy(self, m):
        t = m.group(0)
        if re.fullmatch(r"[0-9a-fA-F-]+", t):  # hashes, uuids, object ids
            return t
        if not (re.search(r"[a-z]", t) and re.search(r"[A-Z]", t) and re.search(r"[0-9]", t)):
            return t
        if "_" in t and t.lower() == t:  # snake_case identifiers
            return t
        self._bump("secret-like")
        return "[REDACTED:secret-like]"


# ----------------------------------------------------------------- extraction
SYS_KEEP = {"turn_duration", "away_summary", "compact_boundary", "stop_hook_summary", "api_error", "informational", "local_command"}
REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


def strip_reminders(s):
    return REMINDER_RE.sub("[system-reminder omitted]", s) if isinstance(s, str) else s


def block_text(content):
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict):
            if b.get("type") == "text":
                out.append(b.get("text", ""))
            elif b.get("type") == "image":
                out.append("[image omitted]")
            elif b.get("type") == "tool_reference":
                out.append(f"[tool reference: {b.get('tool_name', '')}]")
            else:
                out.append(f"[{b.get('type')} block omitted]")
        else:
            out.append(str(b))
    return "\n".join(out)


def classify_user_text(r, text):
    if r.get("isCompactSummary"):
        return "session.compact_summary"
    if "<task-notification>" in text:
        return "task.notification"
    if "<agent-message" in text:
        return "agent.handback"
    if r.get("isMeta"):
        return "user.meta"
    return "user.prompt"


def extract_events(r, excluded):
    """Yield (block_index, kind, payload dict) for one JSONL record; count excluded kinds."""
    t = r.get("type")
    if t == "assistant":
        for i, b in enumerate(r.get("message", {}).get("content", []) or []):
            bt = b.get("type")
            if bt == "text":
                yield i, "assistant.text", {"text": b.get("text", "")}
            elif bt == "tool_use":
                yield i, "tool.call", {"id": b.get("id"), "name": b.get("name"), "input": b.get("input", {})}
            else:
                excluded[f"assistant.{bt}"] = excluded.get(f"assistant.{bt}", 0) + 1
    elif t == "user":
        c = r.get("message", {}).get("content")
        if isinstance(c, str):
            yield 0, classify_user_text(r, c), {"text": strip_reminders(c)}
        else:
            for i, b in enumerate(c or []):
                bt = b.get("type")
                if bt == "tool_result":
                    tur = r.get("toolUseResult") if isinstance(r.get("toolUseResult"), dict) else {}
                    yield i, "tool.result", {"tool_use_id": b.get("tool_use_id"), "is_error": bool(b.get("is_error")),
                                              "content": strip_reminders(block_text(b.get("content"))),
                                              "stdout": tur.get("stdout"), "stderr": tur.get("stderr"),
                                              "interrupted": tur.get("interrupted"),
                                              "background_task": tur.get("backgroundTaskId")}
                elif bt == "text":
                    txt = b.get("text", "")
                    yield i, classify_user_text(r, txt), {"text": strip_reminders(txt)}
                else:
                    excluded[f"user.{bt}"] = excluded.get(f"user.{bt}", 0) + 1
    elif t == "attachment":
        a = r.get("attachment", {})
        if a.get("type") == "queued_command":
            txt = a.get("prompt", "")
            kind = "agent.handback" if "<agent-message" in txt else ("task.notification" if "<task-notification>" in txt else "user.queued")
            yield 0, kind, {"text": strip_reminders(txt if isinstance(txt, str) else block_text(txt))}
        else:
            k = f"attachment.{a.get('type')}"
            excluded[k] = excluded.get(k, 0) + 1
    elif t == "system":
        st = r.get("subtype")
        if st in SYS_KEEP:
            payload = {"subtype": st, "content": r.get("content")}
            if st == "turn_duration":
                payload["content"] = f"turn duration {round((r.get('durationMs') or 0) / 1000)} s, messages {r.get('messageCount')}"
            if st == "stop_hook_summary":
                payload["content"] = f"hooks run: {r.get('hookCount')}, errors: {len(r.get('hookErrors') or [])}"
            yield 0, f"system.{st}", payload
        else:
            excluded[f"system.{st}"] = excluded.get(f"system.{st}", 0) + 1
    else:
        excluded[f"record.{t}"] = excluded.get(f"record.{t}", 0) + 1


# ----------------------------------------------------------------- rendering
def fence(s, lang=""):
    s = s if s is not None else ""
    run = max([len(x) for x in re.findall(r"`+", s)] + [2])
    f = "`" * (run + 1)
    return f"{f}{lang}\n{s}\n{f}"


def cap(s, stats):
    if s and len(s) > EVENT_MAX_CHARS:
        stats["truncated"] = stats.get("truncated", 0) + 1
        omitted = len(s) - 45_000
        return s[:40_000] + f"\n[TRUNCATED: {omitted} chars omitted by cc-live-sync]\n" + s[-5_000:]
    return s


TOOL_FIELDS = {"Bash": ["description", "command", "run_in_background", "timeout"],
               "PowerShell": ["description", "command", "run_in_background", "timeout"],
               "Read": ["file_path", "offset", "limit", "pages"],
               "Write": ["file_path", "content"], "Edit": ["file_path", "old_string", "new_string", "replace_all"],
               "Agent": ["description", "subagent_type", "run_in_background", "prompt"],
               "Grep": ["pattern", "path", "glob", "output_mode"], "Glob": ["pattern", "path"]}
CONTENT_FIELDS = {"content", "old_string", "new_string"}


def render_event(ev, red, ctx, stats):
    """Return markdown for one event. ctx: per-stream dict with 'tools' {id: {name, private}}."""
    kind, pl = ev["kind"], ev["payload"]
    hdr = f'<a id="e{ev["seq"]:06d}"></a>\n#### #{ev["seq"]} · {ev["ts"] or "-"} · `{kind}` · id `{ev["eid"]}`\n'
    R = red.text

    def body_guard(text, private=False, strict=False):
        if text is None:
            return ""
        if red.contains_forbidden(text):
            stats["forbidden"] = stats.get("forbidden", 0) + 1
            return f"[REDACTED:private-material-verbatim — {len(text)} chars]"
        if private and (strict or len(text) > PRIVATE_SHORT_KEEP):
            stats["private"] = stats.get("private", 0) + 1
            return f"[REDACTED:private-material — {len(text)} chars, {text.count(chr(10)) + 1} lines]"
        return cap(R(text), stats)

    if kind == "tool.call":
        name, inp = pl.get("name"), pl.get("input") or {}
        raw = json.dumps(inp, ensure_ascii=False)
        private = red.is_private_ref(raw)
        ctx["tools"][pl.get("id")] = {"name": name, "private": private}
        lines = [hdr, f"**Tool call** `{name}`" + (" · references private material (content redacted)" if private else "") + f" · tool_use_id `{pl.get('id')}`\n"]
        fields = TOOL_FIELDS.get(name)
        if fields and isinstance(inp, dict):
            for k in fields + [k for k in inp if k not in fields]:
                if k not in inp:
                    continue
                v = inp[k]
                v = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                if k in CONTENT_FIELDS:
                    v = body_guard(v, private, strict=True)
                    lines.append(f"- `{k}`:\n\n{fence(v)}\n")
                elif k == "command" or "\n" in v or len(v) > 160:
                    lines.append(f"- `{k}`:\n\n{fence(body_guard(v), 'bash' if k == 'command' else '')}\n")
                else:
                    lines.append(f"- `{k}`: `{R(v)}`")
        else:
            lines.append(fence(body_guard(json.dumps(inp, ensure_ascii=False, indent=1), private, strict=True), "json"))
        return "\n".join(lines) + "\n"
    if kind == "tool.result":
        meta = ctx["tools"].get(pl.get("tool_use_id"), {})
        private = meta.get("private", False)
        content = pl.get("content") or ""
        if private or red.is_private_ref(content):
            private = True
        strict = private and meta.get("name") not in ("Bash", "PowerShell")
        m = re.search(r"Exit code (\d+)", content[:300] + (content[-300:] if len(content) > 300 else ""))
        status = "ERROR" if pl.get("is_error") else "ok"
        out = [hdr, f"**Tool result** for `{meta.get('name', '?')}` · tool_use_id `{pl.get('tool_use_id')}` · status **{status}**"
               + (f" · exit code {m.group(1)}" if m else "") + (" · interrupted" if pl.get("interrupted") else "")
               + (f" · background task `{pl.get('background_task')}`" if pl.get("background_task") else "") + "\n"]
        if pl.get("stdout") is not None or pl.get("stderr"):
            out.append("stdout:\n\n" + fence(body_guard(pl.get("stdout") or "", private, strict)))
            if pl.get("stderr"):
                out.append("\nstderr:\n\n" + fence(body_guard(pl.get("stderr"), private, strict)))
            if not (pl.get("stdout") or pl.get("stderr")) and content:
                out.append("\nresult:\n\n" + fence(body_guard(content, private, strict)))
        else:
            out.append(fence(body_guard(content, private, strict)))
        return "\n".join(out) + "\n"
    if kind == "task.output":
        return hdr + f"**Background task output** `{pl.get('task')}` bytes {pl.get('start')}–{pl.get('end')}\n\n" + fence(body_guard(pl.get("text"), red.is_private_ref(pl.get("text")))) + "\n"
    if kind.startswith("system."):
        return hdr + f"**System** `{pl.get('subtype')}`: " + body_guard(str(pl.get("content") or "")) + "\n"
    label = {"user.prompt": "User prompt", "user.queued": "User message (queued while busy)", "user.meta": "Meta message",
             "assistant.text": "Assistant", "agent.handback": "Subagent hand-back", "task.notification": "Task notification",
             "session.compact_summary": "Context compaction summary"}.get(kind, kind)
    txt = body_guard(pl.get("text") or "")
    if kind == "assistant.text":
        return hdr + f"**{label}:**\n\n{txt}\n"
    return hdr + f"**{label}:**\n\n{fence(txt)}\n"


# ----------------------------------------------------------------- streams
def discover_streams(cfg):
    """Return list of stream dicts: id, kind, session, path, label."""
    out = []
    since = parse_ts(cfg.get("since")) or dt.datetime(1970, 1, 1, tzinfo=UTC)
    for src in cfg["sources"]:
        proj = src["project_dir"]
        for f in sorted(glob.glob(os.path.join(proj, "*.jsonl"))):
            if dt.datetime.fromtimestamp(os.path.getmtime(f), UTC) < since:
                continue
            sid = os.path.basename(f)[:-6]
            out.append({"id": f"main:{sid}", "kind": "main", "session": sid, "path": f, "label": "main session"})
            for af in sorted(glob.glob(os.path.join(proj, sid, "subagents", "agent-*.jsonl"))):
                aid = os.path.basename(af)[6:-6]
                meta = load_json(af[:-6] + ".meta.json", {})
                out.append({"id": f"agent:{sid}:{aid}", "kind": "agent", "session": sid, "path": af,
                            "label": meta.get("description") or aid, "agent": aid})
            for tdir in src.get("tasks_dirs", []):
                for tf in sorted(glob.glob(os.path.join(tdir, sid, "tasks", "b*.output"))):
                    tid = os.path.basename(tf)[:-7]
                    out.append({"id": f"task:{sid}:{tid}", "kind": "task", "session": sid, "path": tf, "label": tid, "task": tid})
    return out


def session_dir_name(state, sid, first_ts):
    s = state["sessions"].setdefault(sid, {})
    if "dir" not in s:
        d = (first_ts or now_utc()).astimezone(TPE).strftime("%Y%m%d")
        s["dir"] = f"{d}-{sid[:8]}"
    return s["dir"]


class Syncer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.red = Redactor(cfg["redact"])
        self.state = load_json(p("state", "state.json"), {"streams": {}, "sessions": {}, "batches": [], "version": VERSION})
        self.repo = cfg["repo_dir"]
        self.out_root = os.path.join(self.repo, *cfg["out_subdir"].split("/"))

    # ---- id store (dedupe) ----
    def _ids_path(self, sid):
        return p("state", "ids", hashlib.sha1(sid.encode()).hexdigest()[:16] + ".txt")

    def _load_ids(self, sid):
        try:
            return set(open(self._ids_path(sid), encoding="utf-8").read().split())
        except FileNotFoundError:
            return set()

    def save_state(self):
        atomic_write(p("state", "state.json"), json.dumps(self.state, ensure_ascii=False, indent=1))

    # ---- reading ----
    def read_new(self, stream, st):
        path = stream["path"]
        try:
            size = os.path.getsize(path)
        except OSError:
            return [], st["offset"]
        if size < st["offset"]:  # truncated / rewritten: rescan, dedupe protects us
            log(f"source shrank, rescanning {stream['id']}")
            st["offset"] = 0
            st["rescans"] = st.get("rescans", 0) + 1
        if size == st["offset"]:
            return [], st["offset"]
        with open(path, "rb") as f:
            f.seek(st["offset"])
            data = f.read(size - st["offset"])
        if stream["kind"] == "task":
            # task output: take everything up to the last newline (or all if file is stable for 5 s)
            cut = data.rfind(b"\n") + 1
            if cut == 0 and time.time() - os.path.getmtime(path) > 5:
                cut = len(data)
            return ([(st["offset"], st["offset"] + cut, data[:cut])] if cut else []), st["offset"] + cut
        cut = data.rfind(b"\n") + 1  # only complete lines
        lines, pos = [], st["offset"]
        for raw in data[:cut].split(b"\n")[:-1]:
            lines.append((pos, raw))
            pos += len(raw) + 1
        return lines, st["offset"] + cut

    # ---- one cycle ----
    def sync_once(self, push=True, reason="timer"):
        t0 = now_utc()
        self.red.refresh_forbidden()
        streams = discover_streams(self.cfg)
        new_events, lags, touched_sessions = 0, [], set()
        stats = {}
        for s in streams:
            st = self.state["streams"].setdefault(s["id"], {"offset": 0, "seq": 0, "part": 1, "turn": 0, "tools": {}, "events": 0,
                                                             "excluded": {}, "first_ts": None, "last_ts": None,
                                                             "kind": s["kind"], "session": s["session"], "label": s["label"]})
            st["label"] = s["label"]
            items, new_offset = self.read_new(s, st)
            if not items:
                continue
            ids = self._load_ids(s["id"])
            md_chunks, new_ids = [], []
            ctx = {"tools": st["tools"]}
            for it in items:
                evs = []
                if s["kind"] == "task":
                    start, end, raw = it
                    txt = raw.decode("utf-8", errors="replace")
                    ts = iso(dt.datetime.fromtimestamp(os.path.getmtime(s["path"]), UTC))
                    evs.append((f"{s['task']}:{start}", ts, "task.output", {"task": s["task"], "start": start, "end": end, "text": txt}))
                else:
                    pos, raw = it
                    try:
                        r = json.loads(raw.decode("utf-8"))
                    except Exception:
                        st["bad_lines"] = st.get("bad_lines", 0) + 1
                        continue
                    for bi, kind, pl in extract_events(r, st["excluded"]):
                        evs.append((f"{(r.get('uuid') or 'pos' + str(pos))}:{bi}", r.get("timestamp"), kind, pl))
                for eid, ts, kind, pl in evs:
                    if eid in ids:
                        st["dupes_skipped"] = st.get("dupes_skipped", 0) + 1
                        continue
                    st["seq"] += 1
                    ev = {"seq": st["seq"], "eid": eid, "ts": ts, "kind": kind, "payload": pl}
                    if s["kind"] == "main" and kind == "user.prompt":
                        st["turn"] += 1
                        md_chunks.append(f"\n## Turn {st['turn']}\n\n")
                    md_chunks.append(render_event(ev, self.red, ctx, stats))
                    ids.add(eid)
                    new_ids.append(eid)
                    st["events"] += 1
                    st["by_kind"] = st.get("by_kind", {})
                    st["by_kind"][kind] = st["by_kind"].get(kind, 0) + 1
                    tsd = parse_ts(ts)
                    if tsd:
                        st["first_ts"] = st["first_ts"] or iso(tsd)
                        st["last_ts"] = iso(tsd)
                        lags.append((t0 - tsd).total_seconds())
            # prune resolved tool ids to keep state small
            if len(st["tools"]) > 400:
                for k in list(st["tools"])[:-200]:
                    st["tools"].pop(k, None)
            if md_chunks:
                self._append(s, st, "".join(md_chunks))
                os.makedirs(p("state", "ids"), exist_ok=True)
                with open(self._ids_path(s["id"]), "a", encoding="utf-8") as f:
                    f.write("\n".join(new_ids) + "\n")
                new_events += len(new_ids)
                touched_sessions.add(s["session"])
            st["offset"] = new_offset
        for k, v in self.red.counts.items():
            self.state.setdefault("redactions", {})[k] = self.state.get("redactions", {}).get(k, 0) + v
        self.red.counts = {}
        for k, v in stats.items():
            self.state.setdefault("guards", {})[k] = self.state.get("guards", {}).get(k, 0) + v
        result = {"at": iso(t0), "reason": reason, "new_events": new_events}
        if lags:
            lags.sort()
            result["lag_p50_s"] = round(lags[len(lags) // 2], 1)
            result["lag_max_s"] = round(lags[-1], 1)
        if new_events:
            self.state["last_events_at"] = iso(t0)
            self.write_index(streams, result)
            committed = self.commit(f"cc-live: +{new_events} events ({reason}) {iso(t0)}")
            result["committed"] = committed
        self.save_state()  # offsets persisted only after content is written + committed locally
        if push:
            result["push"] = self.push()
        if new_events or result.get("push") not in (None, "nothing"):
            self.state["batches"] = (self.state.get("batches", []) + [result])[-200:]
            self.save_state()
        return result

    def _append(self, s, st, text):
        sdir = session_dir_name(self.state, s["session"], parse_ts(st.get("first_ts")))
        if s["kind"] == "main":
            rel = f"sessions/{sdir}/main"
        elif s["kind"] == "agent":
            rel = f"sessions/{sdir}/agents/{s['agent']}"
        else:
            rel = f"sessions/{sdir}/tasks/{s['task']}"
        d = os.path.join(self.out_root, *rel.split("/"))
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"part-{st['part']:04d}.md")
        if os.path.exists(path) and os.path.getsize(path) > PART_MAX_BYTES:
            st["part"] += 1
            path = os.path.join(d, f"part-{st['part']:04d}.md")
        if not os.path.exists(path):
            head = (f"# {s['kind']} stream · session `{s['session'][:8]}` · {Redactor._norm(self.red.text(s['label']))[:120]}\n\n"
                    f"Part {st['part']}. Redacted, visible-only Claude Code record mirrored by cc-live-sync {VERSION}. "
                    f"See [INDEX](../../../../INDEX.md) for scope, gaps and redaction rules.\n\n")
            if s["kind"] != "main":
                head = head.replace("../../../../INDEX.md", "../../../../../INDEX.md")
            text = head + text
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(text)
        st["files"] = sorted(set(st.get("files", []) + [f"{rel}/part-{st['part']:04d}.md"]))

    # ---- index ----
    def write_index(self, streams, result):
        ss = self.state["streams"]
        sessions = {}
        for sid_key, st in ss.items():
            sessions.setdefault(st["session"], []).append((sid_key, st))
        lines = ["# CC live record — index", "",
                 "Redacted mirror of the **visible** Claude Code (CC) record for this project: user prompts, assistant text, tool calls, "
                 "tool results (stdout/stderr), background task output, subagent transcripts, task notifications and system notices. "
                 "Written by `tools/cc_live_sync` (independent background syncer + CC hooks). Not a summary: every visible event is "
                 "kept in order, with private content replaced by explicit `[REDACTED:…]` markers.", "",
                 f"- Last sync with new events: **{result['at']}** (Asia/Taipei {parse_ts(result['at']).astimezone(TPE).strftime('%Y-%m-%d %H:%M:%S')})",
                 f"- This batch: {result['new_events']} new events, reason `{result['reason']}`"
                 + (f", lag p50 {result.get('lag_p50_s')} s / max {result.get('lag_max_s')} s (CC write → batch build)" if "lag_p50_s" in result else ""),
                 f"- Total events mirrored: **{sum(st['events'] for st in ss.values())}** across {len(sessions)} session(s), {len(ss)} stream(s)",
                 f"- Sync cadence: batch every {self.cfg['interval_sec']} s while new events exist; immediate flush on CC `Stop`, `SubagentStop`, `PreCompact`, `SessionEnd` hooks.",
                 f"- Redactions so far: {json.dumps(self.state.get('redactions', {}), ensure_ascii=False)}; guards: {json.dumps(self.state.get('guards', {}), ensure_ascii=False)}",
                 "", "## How to read", "",
                 "Each session folder has `main/part-NNNN.md` (the main conversation, split into `## Turn N` sections), "
                 "`agents/<agentId>/part-NNNN.md` (one per subagent) and `tasks/<taskId>/part-NNNN.md` (background command output). "
                 "Events are numbered per stream (`#seq`) with timestamp, kind and source event id. Parts roll over at ~300 KB.", "",
                 "## Sessions", ""]
        for sid in sorted(sessions, key=lambda k: self.state["sessions"].get(k, {}).get("dir", k), reverse=True):
            items = sorted(sessions[sid], key=lambda x: (x[1]["kind"] != "main", x[1]["kind"], x[0]))
            sdir = self.state["sessions"].get(sid, {}).get("dir", sid[:8])
            tot = sum(st["events"] for _, st in items)
            last = max((st.get("last_ts") or "" for _, st in items), default="")
            lines += [f"### Session `{sid[:8]}` ({sdir}) — {tot} events, last event {last or '-'}", "",
                      "| Stream | Label | Events | First | Last | Files |", "|---|---|---|---|---|---|"]
            for key, st in items:
                files = ", ".join(f"[{f.split('/')[-2] if st['kind'] != 'main' else 'main'}/{f.split('/')[-1]}](sessions/{f.split('sessions/', 1)[-1]})" for f in st.get("files", []))
                label = Redactor._norm(self.red.text(st.get("label", "")))[:70].replace("|", "/")
                lines.append(f"| {st['kind']} | {label} | {st['events']} | {st.get('first_ts') or '-'} | {st.get('last_ts') or '-'} | {files} |")
            lines.append("")
        lines += ["## Scope and known gaps (read before trusting completeness)", "",
                  "- **Excluded by design:** model thinking blocks (hidden reasoning), API request/response records, account/credential records, "
                  "system prompt, `<system-reminder>` blocks, attachments other than queued user messages. Counts of excluded records per stream are in `status.json`.",
                  "- **Not available in transcripts:** terminal-only UI rendering (spinners, permission dialogs, colour), keystrokes, the content of "
                  "tool outputs that CC itself truncated or persisted to a side file (only CC's visible preview is in the transcript).",
                  "- **Redacted:** personal paths/usernames/e-mail, organisation and customer names, secrets/tokens/keys/passwords, URL query "
                  "parameters (except a safe allow-list), private course/question/textbook content (tool I/O touching private folders longer "
                  f"than {PRIVATE_SHORT_KEEP} chars, and any text matching a verbatim line of the private corpus).",
                  f"- **Truncation:** single events longer than {EVENT_MAX_CHARS} chars keep the first 40,000 and last 5,000 chars with an explicit marker.",
                  "- Background task output is captured from the task output file; agent `.output` files are the same as subagent transcripts and are not duplicated.",
                  "", "Machine-readable status: [`status.json`](status.json).", ""]
        atomic_write(os.path.join(self.out_root, "INDEX.md"), "\n".join(lines))
        status = {"generated_at": result["at"], "version": VERSION, "last_batch": result,
                  "total_events": sum(st["events"] for st in ss.values()),
                  "streams": {k: {kk: st.get(kk) for kk in ("kind", "session", "events", "first_ts", "last_ts", "files", "by_kind", "excluded", "dupes_skipped", "bad_lines", "rescans")}
                              for k, st in ss.items()},
                  "redactions": self.state.get("redactions", {}), "guards": self.state.get("guards", {}),
                  "recent_batches": self.state.get("batches", [])[-20:]}
        atomic_write(os.path.join(self.out_root, "status.json"), json.dumps(status, ensure_ascii=False, indent=1))

    # ---- git ----
    def git(self, *args, check=True, timeout=120):
        r = subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        if check and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} -> {r.returncode}: {r.stderr.strip()[:400]}")
        return r

    def commit(self, msg):
        self.git("add", "-A", "--", self.cfg["out_subdir"])
        if self.git("diff", "--cached", "--quiet", check=False).returncode == 0:
            return False
        full = msg + ("\n\n" + self.cfg["commit_trailer"] if self.cfg.get("commit_trailer") else "")
        self.git("-c", "user.name=" + self.cfg.get("git_name", "cc-live-sync"), "-c", "user.email=" + self.cfg.get("git_email", "cc-live-sync@users.noreply.github.com"),
                 "commit", "-q", "-m", full)
        return True

    def push(self):
        st = self.state
        if time.time() < st.get("next_push_at", 0):
            return "backoff"
        ahead = self.git("rev-list", "--count", f"origin/{self.cfg['branch']}..HEAD", check=False)
        if ahead.returncode == 0 and ahead.stdout.strip() == "0":
            return "nothing"
        try:
            self.git("fetch", "-q", "origin", self.cfg["branch"], timeout=90)
            rb = self.git("rebase", "-q", f"origin/{self.cfg['branch']}", check=False)
            if rb.returncode != 0:
                self.git("rebase", "--abort", check=False)
                raise RuntimeError("rebase conflict: " + rb.stderr.strip()[:300])
            self.git("push", "-q", "origin", f"HEAD:{self.cfg['branch']}", timeout=120)
            st["push_failures"] = 0
            st["next_push_at"] = 0
            st["last_push_at"] = iso(now_utc())
            st["last_push_sha"] = self.git("rev-parse", "HEAD").stdout.strip()
            return "pushed"
        except Exception as e:
            n = st.get("push_failures", 0) + 1
            st["push_failures"] = n
            st["next_push_at"] = time.time() + min(300, 10 * 2 ** (n - 1))
            st["last_push_error"] = str(e)[:300]
            log(f"push failed ({n}): {e}")
            return "failed"


# ----------------------------------------------------------------- daemon
def lock_alive():
    hb = load_json(p("state", "daemon.json"), {})
    return hb if hb and time.time() - hb.get("heartbeat", 0) < 90 else None


def run_daemon():
    cfg = load_config()
    if lock_alive() and lock_alive().get("pid") != os.getpid():
        print("daemon already running", lock_alive())
        return
    sy = Syncer(cfg)
    started = time.time()
    atomic_write(p("state", "daemon.json"), json.dumps({"pid": os.getpid(), "started": started, "heartbeat": time.time(), "version": VERSION}))
    log(f"daemon start pid={os.getpid()}")
    last_cycle = 0
    flag = p("state", "flush.request")
    while True:
        try:
            hb = load_json(p("state", "daemon.json"), {})
            if hb.get("pid") != os.getpid():
                log("another daemon took over; exiting")
                return
            if os.path.exists(p("state", "stop.request")):
                os.remove(p("state", "stop.request"))
                sy.sync_once(push=cfg["push"], reason="shutdown")
                log("daemon stop requested")
                os.remove(p("state", "daemon.json"))
                return
            reason = None
            if os.path.exists(flag):
                try:
                    reason = "flush:" + open(flag, encoding="utf-8").read().strip()[:40]
                    os.remove(flag)
                except OSError:
                    reason = "flush"
                time.sleep(2)  # let CC finish writing the transcript lines of this event
            elif time.time() - last_cycle >= cfg["interval_sec"]:
                reason = "timer"
            elif sy.state.get("push_failures") and time.time() >= sy.state.get("next_push_at", 0):
                reason = "retry"
            if reason:
                r = sy.sync_once(push=cfg["push"], reason=reason)
                last_cycle = time.time()
                if r.get("new_events") or r.get("push") in ("pushed", "failed"):
                    log(json.dumps(r))
            atomic_write(p("state", "daemon.json"), json.dumps({"pid": os.getpid(), "started": started, "heartbeat": time.time(), "version": VERSION}))
        except Exception as e:
            log(f"cycle error: {type(e).__name__}: {e}")
            time.sleep(10)
        time.sleep(2)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd == "run":
        run_daemon()
    elif cmd == "once":
        cfg = load_config()
        print(json.dumps(Syncer(cfg).sync_once(push=cfg["push"] and "--no-push" not in argv, reason="manual"), ensure_ascii=False))
    elif cmd == "flush":
        os.makedirs(p("state"), exist_ok=True)
        atomic_write(p("state", "flush.request"), argv[2] if len(argv) > 2 else "manual")
        print("flush requested; daemon alive:", bool(lock_alive()))
    elif cmd == "stop":
        atomic_write(p("state", "stop.request"), "stop")
        print("stop requested")
    elif cmd == "status":
        st = load_json(p("state", "state.json"), {})
        print(json.dumps({"daemon": lock_alive(), "total_events": sum(s.get("events", 0) for s in st.get("streams", {}).values()),
                          "last_push_at": st.get("last_push_at"), "last_push_sha": st.get("last_push_sha"),
                          "push_failures": st.get("push_failures"), "last_batch": (st.get("batches") or [None])[-1]}, indent=1, ensure_ascii=False))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
