"""集中設定讀取。目前只有 Mock Exam 的考試規格（config/exam_profile.json），
避免像 75 題、90 分鐘這種正式考試規格散落寫死在 API 或前端 JS 裡。
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAM_PROFILE_PATH = PROJECT_ROOT / "config" / "exam_profile.json"


def load_exam_profile() -> dict:
    return json.loads(EXAM_PROFILE_PATH.read_text(encoding="utf-8"))
