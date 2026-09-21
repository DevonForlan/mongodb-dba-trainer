"""Centralized settings loading. Currently only the mock exam profile
(config/exam_profile.json), so exam parameters like 75 questions / 90
minutes aren't hardcoded and scattered across API code and frontend JS.
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAM_PROFILE_PATH = PROJECT_ROOT / "config" / "exam_profile.json"


def load_exam_profile() -> dict:
    return json.loads(EXAM_PROFILE_PATH.read_text(encoding="utf-8"))
