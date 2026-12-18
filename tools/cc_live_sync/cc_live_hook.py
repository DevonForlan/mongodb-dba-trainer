#!/usr/bin/env python3
"""Claude Code hook entry for cc-live-sync. Must return fast and never block CC.

Called by CC hooks (SessionStart / Stop / SubagentStop / PreCompact / SessionEnd).
1. Drops a flush request so the daemon syncs immediately (milestone flush).
2. If no live daemon heartbeat (>90 s), starts the daemon detached.
Always exits 0.
"""
import json
import os
import subprocess
import sys
import time

HOME = os.environ.get("CC_LIVE_HOME") or os.path.join(os.path.expanduser("~"), ".cc-live-sync")


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else "hook"
    try:
        sys.stdin.read()  # consume CC hook payload (unused; daemon discovers transcripts itself)
    except Exception:
        pass
    os.makedirs(os.path.join(HOME, "state"), exist_ok=True)
    with open(os.path.join(HOME, "state", "flush.request"), "w", encoding="utf-8") as f:
        f.write(event)
    alive = False
    try:
        hb = json.load(open(os.path.join(HOME, "state", "daemon.json"), encoding="utf-8"))
        alive = time.time() - hb.get("heartbeat", 0) < 90
    except Exception:
        pass
    if not alive:
        exe = sys.executable
        pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.name == "nt" and os.path.exists(pyw):
            exe = pyw
        script = os.path.join(HOME, "bin", "cc_live_sync.py")
        flags = 0
        if os.name == "nt":
            flags = 0x00000008 | 0x00000200 | 0x01000000  # DETACHED_PROCESS | NEW_PROCESS_GROUP | BREAKAWAY_FROM_JOB
        kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        try:
            subprocess.Popen([exe, script, "run"], creationflags=flags, **kw)
        except OSError:
            subprocess.Popen([exe, script, "run"], creationflags=flags & ~0x01000000, **kw)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
