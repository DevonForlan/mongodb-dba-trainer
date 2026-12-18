#!/usr/bin/env python3
"""Synthetic acceptance tests for cc-live-sync (no network, temp dirs, local bare git remote).

Covers: normal response, multi-line output, stderr + exit code, background agent stream,
background task output (incl. partial line), long output truncation, redaction (path, term,
e-mail, token, PEM, password, URL param, secret-like, private material, verbatim private corpus),
excluded kinds (thinking / api-request / attachments), partial JSONL line, push failure + retry
(persistent queue), restart without duplicates, ordering and count integrity.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))


def rec(uuid, typ, ts, **kw):
    d = {"uuid": uuid, "type": typ, "timestamp": ts, "sessionId": "s1"}
    d.update(kw)
    return json.dumps(d, ensure_ascii=False)


def main():
    tmp = tempfile.mkdtemp(prefix="cclive_test_")
    home, proj, tasks = os.path.join(tmp, "home"), os.path.join(tmp, "proj"), os.path.join(tmp, "tasks")
    remote, repo = os.path.join(tmp, "remote.git"), os.path.join(tmp, "home", "repo")
    os.makedirs(proj); os.makedirs(home)
    sid = "11111111-2222-3333-4444-555555555555"
    os.makedirs(os.path.join(proj, sid, "subagents")); os.makedirs(os.path.join(tasks, sid, "tasks"))
    corpus = os.path.join(tmp, "private", "courses"); os.makedirs(corpus)
    secret_line = "This is a proprietary course sentence that must never appear verbatim in the public mirror output."
    open(os.path.join(corpus, "c1.md"), "w", encoding="utf-8").write(secret_line + "\n")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", remote], check=True)
    subprocess.run(["git", "clone", "-q", remote, repo], check=True)
    open(os.path.join(repo, "README.md"), "w").write("x\n")
    subprocess.run(["git", "-C", repo, "add", "."], check=True)
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init"], check=True)
    subprocess.run(["git", "-C", repo, "push", "-q", "origin", "HEAD:master"], check=True)
    cfg = {"repo_dir": repo, "branch": "master", "out_subdir": "docs/cc-live", "interval_sec": 45, "push": True,
           "sources": [{"project_dir": proj, "tasks_dirs": [tasks]}], "since": "2000-01-01T00:00:00Z",
           "redact": {"path_prefixes": [[r"C:\Users\tester\Work\proj", "<PROJECT>"], [r"C:\Users\tester", "<HOME>"]],
                      "terms": [["AcmeBank", "<CUSTOMER>"], ["tester", "<USER>"]],
                      "private_markers": ["/private/", "course_cache"], "private_allow": ["_verification"],
                      "redact_filenames_under": [r"C:\Users\tester\Downloads"],
                      "forbidden_sources": [{"kind": "lines", "glob": os.path.join(corpus, "*.md")}]}}
    json.dump(cfg, open(os.path.join(home, "config.json"), "w"))
    os.environ["CC_LIVE_HOME"] = home
    spec = importlib.util.spec_from_file_location("ccl", os.path.join(HERE, "cc_live_sync.py"))
    ccl = importlib.util.module_from_spec(spec); spec.loader.exec_module(ccl)
    ccl.HOME = home

    main_f = os.path.join(proj, sid + ".jsonl")
    long_out = "\n".join(f"line {i:05d} " + "x" * 60 for i in range(1200))  # ~ 84k chars
    pem = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC\n-----END PRIVATE KEY-----"
    private_body = ("private course text " * 60)
    lines = [
        rec("u1", "user", "2026-12-18T01:00:00Z", message={"role": "user", "content": "Please run the build. Contact me at someone@example.com"}),
        rec("a1", "assistant", "2026-12-18T01:00:01Z", message={"role": "assistant", "content": [{"type": "thinking", "thinking": "SECRET-REASONING-XYZ"}]}),
        rec("a2", "assistant", "2026-12-18T01:00:02Z", message={"role": "assistant", "content": [{"type": "text", "text": "Running it now from C:\\Users\\tester\\Work\\proj for AcmeBank."}]}),
        rec("a3", "assistant", "2026-12-18T01:00:03Z", message={"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "make build && curl 'https://example.org/f?page=2&token=abcSECRET123'", "description": "Build"}}]}),
        rec("r1", "user", "2026-12-18T01:00:05Z", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "Exit code 2\nstep1 ok\nstep2 FAILED"}]},
            toolUseResult={"stdout": "step1 ok\nstep2 ok\n", "stderr": "error: missing ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 token\npassword=hunter2xyz", "interrupted": False}),
        rec("x1", "api-request", "2026-12-18T01:00:06Z", message={"content": "SYSTEM PROMPT LEAK"}),
        rec("a4", "assistant", "2026-12-18T01:00:07Z", message={"role": "assistant", "content": [{"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "C:\\Users\\tester\\Work\\proj\\private\\course_cache\\c1.txt"}}]}),
        rec("r2", "user", "2026-12-18T01:00:08Z", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t2", "content": private_body}]}),
        rec("a5", "assistant", "2026-12-18T01:00:09Z", message={"role": "assistant", "content": [{"type": "tool_use", "id": "t3", "name": "Bash", "input": {"command": "cat big.log"}}]}),
        rec("r3", "user", "2026-12-18T01:00:10Z", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t3", "content": long_out}]}, toolUseResult={"stdout": long_out, "stderr": ""}),
        rec("a6", "assistant", "2026-12-18T01:00:11Z", message={"role": "assistant", "content": [{"type": "text", "text": "Key:\n" + pem + "\nsecret-like zQ8vX2mN4pL7kR1tY6wE3sA9dF5gH0jK2lZ8xC4vB7nM1"}, {"type": "text", "text": "quote: " + secret_line}]}),
        rec("q1", "attachment", "2026-12-18T01:00:12Z", attachment={"type": "queued_command", "prompt": "also check C:\\Users\\tester\\Downloads\\AcmeBank_contract.pdf"}),
        rec("q2", "attachment", "2026-12-18T01:00:12Z", attachment={"type": "environment", "snapshot": "ENV LEAK"}),
        rec("s1", "system", "2026-12-18T01:00:13Z", subtype="turn_duration", durationMs=13000, messageCount=9),
        rec("u2", "user", "2026-12-18T01:00:14Z", message={"role": "user", "content": "<task-notification><task-id>b1</task-id><status>completed</status></task-notification>"}, isMeta=True),
        rec("u3", "user", "2026-12-18T01:01:00Z", message={"role": "user", "content": "Second turn prompt <system-reminder>INTERNAL REMINDER</system-reminder>"}),
    ]
    with open(main_f, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    agent_f = os.path.join(proj, sid, "subagents", "agent-aaa111.jsonl")
    json.dump({"description": "Synthetic background agent"}, open(agent_f[:-6] + ".meta.json", "w"))
    with open(agent_f, "w", encoding="utf-8") as f:
        f.write(rec("g1", "user", "2026-12-18T01:00:20Z", message={"role": "user", "content": "Agent task brief"}) + "\n")
        f.write(rec("g2", "assistant", "2026-12-18T01:00:21Z", message={"role": "assistant", "content": [{"type": "text", "text": "Agent final report line 1\nline 2"}]}) + "\n")
    task_f = os.path.join(tasks, sid, "tasks", "b1.output")
    with open(task_f, "w", encoding="utf-8") as f:
        f.write("bg out 1\nbg out 2\npartial-no-newline")
    # half-written JSONL line must not be consumed
    with open(main_f, "a", encoding="utf-8") as f:
        f.write('{"uuid": "a9", "type": "assistant", "timestamp": "2026-12-18T01:02:00Z", "message": {"content": [{"type": "text", "text": "late')

    sy = ccl.Syncer(ccl.load_config())
    r1 = sy.sync_once(push=True, reason="test1")
    out_root = os.path.join(repo, "docs", "cc-live")
    allmd = ""
    for dp, _, fs in os.walk(out_root):
        for fn in fs:
            if fn.endswith(".md") or fn.endswith(".json"):
                allmd += open(os.path.join(dp, fn), encoding="utf-8").read()
    mainmd = open(os.path.join(out_root, "sessions", sy.state["sessions"][sid]["dir"], "main", "part-0001.md"), encoding="utf-8").read()
    check("first sync pushed", r1.get("push") == "pushed", str(r1))
    check("normal assistant response kept", "Running it now from <PROJECT> for <CUSTOMER>." in mainmd)
    check("multi-line stdout kept", "step1 ok\nstep2 ok" in mainmd)
    check("stderr shown separately", "stderr:" in mainmd and "error: missing" in mainmd)
    check("exit code + error status", "status **ERROR** · exit code 2" in mainmd)
    check("thinking excluded", "SECRET-REASONING-XYZ" not in allmd)
    check("api-request excluded", "SYSTEM PROMPT LEAK" not in allmd)
    check("non-queued attachments excluded", "ENV LEAK" not in allmd)
    check("system-reminder stripped", "INTERNAL REMINDER" not in allmd and "[system-reminder omitted]" in mainmd)
    check("email redacted", "someone@example.com" not in allmd and "[REDACTED:email]" in mainmd)
    check("github token redacted", "ghp_ABCDEFGHIJ" not in allmd)
    check("password redacted", "hunter2xyz" not in allmd)
    check("URL token param redacted, page kept", "abcSECRET123" not in allmd and "page=2" in mainmd)
    check("PEM redacted", "MIIEvQIBADAN" not in allmd and "[REDACTED:pem]" in mainmd)
    check("secret-like string redacted", "zQ8vX2mN4pL7kR1tY6wE3sA9dF5gH0jK2lZ8xC4vB7nM1" not in allmd)
    check("verbatim private corpus redacted", secret_line[:40] not in allmd and "private-material-verbatim" in mainmd)
    check("private material tool result redacted", "private course text private course text" not in allmd and "[REDACTED:private-material" in mainmd)
    check("private filename under Downloads redacted", "AcmeBank_contract" not in allmd and "[REDACTED:filename]" in mainmd)
    check("user/term/path redacted everywhere", "tester" not in allmd.replace("cc-live-sync", "") and "C:\\Users" not in allmd)
    check("long output truncated with marker", "[TRUNCATED:" in mainmd and "line 01199" in mainmd)
    check("queued user message captured", "User message (queued while busy)" in mainmd)
    check("task notification captured", "`task.notification`" in mainmd)
    check("system turn duration captured", "turn duration 13 s" in mainmd)
    check("turn segmentation", "## Turn 1" in mainmd and "## Turn 2" in mainmd)
    check("partial JSONL line not consumed", "late" not in mainmd)
    check("background agent stream written", "Agent final report line 1\nline 2" in allmd)
    check("task output complete lines only", "bg out 2" in allmd and "partial-no-newline" not in allmd)
    check("INDEX written", os.path.exists(os.path.join(out_root, "INDEX.md")))

    # ---- push failure -> queue -> retry
    with open(main_f, "a", encoding="utf-8") as f:
        f.write(' arrives"}]}}\n')
        f.write(rec("a10", "assistant", "2026-12-18T01:03:00Z", message={"role": "assistant", "content": [{"type": "text", "text": "after outage"}]}) + "\n")
    os.rename(remote, remote + ".down")
    r2 = sy.sync_once(push=True, reason="test2")
    check("push failure detected and queued", r2.get("push") == "failed" and sy.state.get("push_failures") == 1, str(r2))
    ahead = subprocess.run(["git", "-C", repo, "rev-list", "--count", "origin/master..HEAD"], capture_output=True, text=True).stdout.strip()
    check("commit kept locally while offline", ahead == "1", ahead)
    r2b = sy.sync_once(push=True, reason="test2b")
    check("backoff respected", r2b.get("push") == "backoff", str(r2b))
    os.rename(remote + ".down", remote)
    sy.state["next_push_at"] = 0
    r3 = sy.sync_once(push=True, reason="test3")
    check("retry pushes queued commit", r3.get("push") == "pushed", str(r3))

    # ---- restart from disk, more events, no duplicates
    with open(task_f, "a", encoding="utf-8") as f:
        f.write("\nbg out 3\n")
    sy2 = ccl.Syncer(ccl.load_config())
    sy2.state["streams"][f"main:{sid}"]["offset"] = 0  # simulate lost offset -> dedupe must protect
    r4 = sy2.sync_once(push=True, reason="restart")
    mainmd = open(os.path.join(out_root, "sessions", sy2.state["sessions"][sid]["dir"], "main", "part-0001.md"), encoding="utf-8").read()
    check("half line completed after restart", "late arrives" in mainmd)
    check("no duplicate events after offset loss", mainmd.count("after outage") == 1 and sy2.state["streams"][f"main:{sid}"].get("dupes_skipped", 0) > 0)
    allmd = ""
    for dp, _, fs in os.walk(out_root):
        for fn in fs:
            if fn.endswith(".md"):
                allmd += open(os.path.join(dp, fn), encoding="utf-8").read()
    check("partial task line flushed once complete", allmd.count("partial-no-newline") == 1 and "bg out 3" in allmd)
    seqs = [int(x) for x in re.findall(r"^#### #(\d+) ", mainmd, re.M)]
    check("sequence strictly increasing and gap-free", seqs == list(range(1, len(seqs) + 1)), str(seqs[:5]))
    ts = re.findall(r"^#### #\d+ · (\S+) ", mainmd, re.M)
    check("source order preserved (timestamps non-decreasing)", ts == sorted(ts))
    expected_main = 16  # visible events: u1,a2,a3,r1,a4,r2,a5,r3,a6(2 blocks),q1,s1,u2,u3,a9,a10
    check("main event count == expected visible events", len(seqs) == expected_main == sy2.state["streams"][f"main:{sid}"]["events"], f"{len(seqs)} vs {expected_main}")
    remote_log = subprocess.run(["git", "--git-dir", remote, "log", "--oneline", "master"], capture_output=True, text=True).stdout
    n_commits = sum(1 for b in sy2.state["batches"] if b.get("committed"))
    check("remote has every committed batch (no loss)", remote_log.count("cc-live:") == n_commits >= 3, f"{remote_log.count('cc-live:')} vs {n_commits}")
    rem_main = subprocess.run(["git", "--git-dir", remote, "show", f"master:docs/cc-live/sessions/{sy2.state['sessions'][sid]['dir']}/main/part-0001.md"], capture_output=True, text=True, encoding="utf-8").stdout
    check("remote content identical to local", rem_main == mainmd)
    ok = sum(1 for r in RESULTS if r[1])
    print(f"\n{ok}/{len(RESULTS)} checks passed")
    json.dump({"passed": ok, "total": len(RESULTS), "checks": [{"name": n, "pass": p_} for n, p_, _ in RESULTS], "at": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(HERE, "..", "test_results.json"), "w"), indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
