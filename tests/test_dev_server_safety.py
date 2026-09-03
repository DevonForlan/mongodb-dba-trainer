"""Safety hardening（M17.5 事後修正）：驗證 `scripts/dev_server.py` 的
`stop()` 只會停止自己追蹤的那個 PID，絕對不會像 `taskkill //F //IM python.exe`
那樣影響本機其他無關的 Python process；並且靜態掃描整個專案，確保沒有任何
地方寫死廣域 kill-all-python 的指令。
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
# .claude/ 是 Claude Code 自己的 session log/state，不是專案原始碼——裡面會
# 逐字記錄過去下過的指令（包含被這個測試盯上的那次 taskkill），本來就不該被
# 當成「專案程式碼裡有沒有寫死危險指令」來檢查。
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".claude"}
SCAN_SUFFIXES = {".py", ".sh", ".ps1", ".md", ".json", ".js", ".yml", ".yaml"}
# 這個測試檔自己必須定義 FORBIDDEN_PATTERN 的內容才能拿去比對，所以本來就會
# 「命中自己」——跟 linter 通常會排除自己的規則定義檔是同樣的道理，排除它不是
# 在放水，而是這個掃描本來就無法（也不需要）檢查自己怎麼描述被禁止的樣式。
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
    """啟動一個「跟這個 dev server 完全無關」的 control process，模擬本機當下
    正在跑的其他 Python 程式；驗證 stop() 之後它完全不受影響——這正是
    `taskkill /IM python.exe` 原本會誤傷的那種情境。"""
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
    """PID 檔案裡記的 PID 早就不存在了（例如上次沒有正常關閉）——應該安全地
    當作 no-op、清掉過期檔案，不能因為找不到就回頭去猜/掃描其他 process。"""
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
    """真的啟動一次：PID 檔案寫入的是自己的 PID、server 真的活著能回應，然後
    乾淨停止並確認 process 真的結束。"""
    import urllib.request

    pid = dev_server.start(port=8955)
    try:
        assert dev_server.PID_FILE.exists()
        assert int(dev_server.PID_FILE.read_text().strip()) == pid
        assert dev_server._pid_running(pid) is True

        # 30 秒（不是原本的 15 秒）——實測發現在系統負載較高（例如同時有多個
        # pytest/Docker 操作在跑）時，uvicorn 子行程啟動偶爾會超過 15 秒，
        # 造成這個測試假性失敗（dev_server.py 本身沒問題，手動重跑/單獨跑都
        # 過），加大緩衝時間讓測試在正常延遲範圍內穩定通過。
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
