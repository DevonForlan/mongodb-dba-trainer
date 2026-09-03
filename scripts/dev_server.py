"""手動 live regression 測試用的 FastAPI dev server 啟停工具。

安全性背景：M17.5 驗證時曾經用 Windows 內建、依「行程名稱」做廣域比對的
關閉指令來結束測試用的 uvicorn。這種依名稱比對的指令會終止本機所有同名的
行程，不管是不是這個專案啟動的——如果剛好有其他無關的 Python 程式在跑，
會被一起誤殺。

這個模組改成：`start()` 啟動 uvicorn 後，把它自己的 PID 寫進
`scripts/.dev-server.pid`；`stop()` 只讀這個檔案、只對這一個 PID 送
`SIGTERM`，絕對不會用行程名稱去廣域比對/砍掉其他 Python process。

用法：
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
    """檢查「這一個」PID 是否還活著。故意用 `tasklist /FI "PID eq <pid>"`
    （精確比對單一 PID，不是名稱），而不是 `os.kill(pid, 0)`——實測發現
    Windows 上 `os.kill(pid, 0)` 在 process 剛被 SIGTERM 終止後的短時間內仍會
    回報「還活著」，會讓 stop() 誤判成失敗。這裡的 tasklist 呼叫本身也是
    PID-scoped，不是依名稱做廣域比對，跟這個模組要避免的 `taskkill /IM` 那種
    廣域行為是兩回事。"""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return str(pid) in result.stdout


def start(port: int = DEFAULT_PORT, log_path: Path | None = None) -> int:
    """啟動 uvicorn，回傳它的 PID。如果 PID 檔案顯示已經有一個活著的 dev
    server，直接回傳那個既有的 PID，不會重複啟動第二個。"""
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
    """只停止 PID_FILE 記錄的那一個 PID。找不到 PID 檔案、或檔案裡的 PID
    早就不存在了，都當作安全的 no-op（順便清掉過期的 PID 檔案），不會回頭去
    用行程名稱掃描/猜測要砍哪一個 process。"""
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
