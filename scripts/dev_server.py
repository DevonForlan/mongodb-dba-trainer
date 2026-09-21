"""A FastAPI dev server start/stop tool for manual live regression testing.

Safety background: during M17.5 verification, a Windows built-in shutdown
command that does a broad match on "process name" was once used to end the
uvicorn used for testing. A command that matches by name like that terminates
every local process with the same name, regardless of whether this project
started it — if some other unrelated Python program happened to be running,
it would get killed along with it.

This module changes that: after `start()` launches uvicorn, it writes its own
PID into `scripts/.dev-server.pid`; `stop()` only reads this file and sends
`SIGTERM` to that one PID — it will never do a broad match/kill of other
Python processes by name.

Usage:
    python -m scripts.dev_server start [--port 8900]
    python -m scripts.dev_server stop
    python -m scripts.dev_server status
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PID_FILE = ROOT / "scripts" / ".dev-server.pid"
DEFAULT_PORT = 8900


def _pid_running(pid: int) -> bool:
    """Checks whether "this one" PID is still alive. Deliberately uses
    `tasklist /FI "PID eq <pid>"` (an exact match on a single PID, not a name)
    rather than `os.kill(pid, 0)` — testing found that on Windows,
    `os.kill(pid, 0)` can still report "still alive" for a short time right
    after a process is SIGTERM'd, which would make stop() misjudge it as
    failed. This tasklist call is itself PID-scoped, not a broad match by
    name — a different thing entirely from the `taskkill /IM` broad behavior
    this module is meant to avoid."""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return str(pid) in result.stdout


def start(port: int = DEFAULT_PORT, log_path: Path | None = None) -> int:
    """Starts uvicorn and returns its PID. If the PID file shows a dev server is
    already alive, that existing PID is returned directly instead of starting a second one."""
    if PID_FILE.exists():
        existing = int(PID_FILE.read_text().strip())
        if _pid_running(existing):
            return existing

    python_exe = ROOT / ".venv" / "Scripts" / "python.exe"
    if not python_exe.exists():
        python_exe = Path(sys.executable)

    log_path = log_path or (ROOT / "scripts" / "dev-server.log")
    log_file = open(log_path, "w", encoding="utf-8")
    process = subprocess.Popen(
        [str(python_exe), "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=ROOT,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    PID_FILE.write_text(str(process.pid))
    return process.pid


def stop() -> bool:
    """Only stops the one PID recorded in PID_FILE. If the PID file is missing, or
    the PID inside it no longer exists at all, both are treated as a safe no-op
    (also cleaning up the stale PID file) — it never falls back to scanning/
    guessing by process name which process to kill."""
    if not PID_FILE.exists():
        return False

    pid = int(PID_FILE.read_text().strip())
    was_running = _pid_running(pid)
    if was_running:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            was_running = False
        else:
            deadline = time.time() + 10.0
            while time.time() < deadline and _pid_running(pid):
                time.sleep(0.2)

    PID_FILE.unlink(missing_ok=True)
    return was_running


def status() -> int | None:
    if not PID_FILE.exists():
        return None
    pid = int(PID_FILE.read_text().strip())
    return pid if _pid_running(pid) else None


def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop", "status"])
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    if args.action == "start":
        pid = start(port=args.port)
        print(f"Dev server running (PID {pid})")
    elif args.action == "stop":
        stopped = stop()
        print("Dev server stopped." if stopped else "No dev server was running (nothing to stop).")
    else:
        pid = status()
        print(f"Dev server running (PID {pid})" if pid else "Dev server not running.")


if __name__ == "__main__":
    _main()
