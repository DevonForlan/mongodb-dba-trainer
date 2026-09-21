"""Safety hardening (a follow-up fix from M17.5): verifies that `scripts/dev_server.py`'s
`stop()` only ever stops the one PID it tracks, and never affects other unrelated
local Python processes the way `taskkill //F //IM python.exe` would; and statically
scans the whole project to make sure nowhere hardcodes a broad kill-all-python command.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import dev_server  # noqa: E402

FORBIDDEN_PATTERN = re.compile(
    r"taskkill\s+[^\n]*\bpython\.exe\b|pkill\s+[^\n]*python|killall\s+[^\n]*python",
    re.IGNORECASE,
)
# .claude/ is Claude Code's own session log/state, not project source code — it
# records past commands verbatim (including the very taskkill call this test is
# watching for), so it was never meant to be checked as "does the project's own
# code hardcode a dangerous command."
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".claude"}
SCAN_SUFFIXES = {".py", ".sh", ".ps1", ".md", ".json", ".js", ".yml", ".yaml"}
# This test file itself has to define the FORBIDDEN_PATTERN content in order to
# compare against it, so it will naturally "match itself" — the same reasoning a
# linter usually applies when excluding its own rule-definition file. Excluding it
# isn't going easy; this scan simply can't (and doesn't need to) check how it
# itself describes the forbidden pattern.
SELF_PATH = Path(__file__).resolve()


def test_no_broad_python_process_kill_pattern_anywhere_in_repo():
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.resolve() == SELF_PATH:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix not in SCAN_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if FORBIDDEN_PATTERN.search(text):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == [], f"broad python-process-kill pattern found in: {offenders}"


@pytest.fixture()
def clean_pid_file():
    if dev_server.PID_FILE.exists():
        dev_server.PID_FILE.unlink()
    yield
    if dev_server.PID_FILE.exists():
        dev_server.PID_FILE.unlink()


def test_stop_only_kills_tracked_pid_not_unrelated_processes(clean_pid_file):
    """Starts a control process that is "completely unrelated to this dev server",
    simulating some other Python program running locally at the time; verifies it
    is completely unaffected after stop() — this is exactly the kind of situation
    `taskkill /IM python.exe` would have accidentally harmed."""
    control = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    tracked = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    dev_server.PID_FILE.write_text(str(tracked.pid))

    try:
        assert dev_server._pid_running(tracked.pid) is True
        assert dev_server._pid_running(control.pid) is True

        stopped = dev_server.stop()
        assert stopped is True

        time.sleep(1)
        assert dev_server._pid_running(tracked.pid) is False, "tracked PID should have been stopped"
        assert dev_server._pid_running(control.pid) is True, "an unrelated process must never be touched"
    finally:
        for p in (control, tracked):
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=10)


def test_stop_with_no_pid_file_is_a_safe_noop(clean_pid_file):
    assert dev_server.stop() is False


def test_stop_with_stale_pid_cleans_up_file_without_touching_other_processes(clean_pid_file):
    """The PID recorded in the PID file no longer exists at all (e.g. it wasn't shut
    down cleanly last time) — this should be safely treated as a no-op that cleans
    up the stale file, and must never fall back to guessing/scanning other processes
    just because the PID wasn't found."""
    control = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"])
    try:
        fake_dead_pid = 999999999
        dev_server.PID_FILE.write_text(str(fake_dead_pid))
        stopped = dev_server.stop()
        assert stopped is False
        assert not dev_server.PID_FILE.exists()
        assert dev_server._pid_running(control.pid) is True
    finally:
        if control.poll() is None:
            control.terminate()
            control.wait(timeout=10)


def test_start_writes_pid_file_and_server_is_reachable(clean_pid_file):
    """Actually starts it once: the PID file records its own PID, the server is
    really alive and responding, then it's stopped cleanly and the process is
    confirmed to have actually ended."""
    import urllib.request

    pid = dev_server.start(port=8955)
    try:
        assert dev_server.PID_FILE.exists()
        assert int(dev_server.PID_FILE.read_text().strip()) == pid
        assert dev_server._pid_running(pid) is True

        # 30 seconds (not the original 15) — testing found that under heavier
        # system load (e.g. multiple pytest/Docker operations running at once),
        # the uvicorn subprocess occasionally takes more than 15 seconds to start,
        # causing this test to fail spuriously (dev_server.py itself is fine — it
        # passes when rerun manually / run in isolation). The larger buffer lets
        # the test pass reliably within normal latency ranges.
        deadline = time.time() + 30
        last_error = None
        while time.time() < deadline:
            try:
                with urllib.request.urlopen("http://127.0.0.1:8955/api/docker-lab/available", timeout=3) as resp:
                    assert resp.status == 200
                    last_error = None
                    break
            except Exception as e:  # noqa: BLE001
                last_error = e
                time.sleep(0.5)
        assert last_error is None, f"dev server never became reachable: {last_error}"
    finally:
        dev_server.stop()
        assert dev_server._pid_running(pid) is False
