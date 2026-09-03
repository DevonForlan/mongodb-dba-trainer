"""Daily Review 排程邏輯：純函式，不碰 DB，方便單獨測試。

簡單、透明的 spaced repetition（不是 SM-2、不是 Anki 演算法，也不用 ML）：

- 答錯：不論先前 streak 多少，consecutive_correct 歸零，下次複習固定 +1 天。
- 答對：consecutive_correct + 1，新的 streak 決定下次複習間隔：
    第 1 次連續答對 -> +3 天
    第 2 次連續答對 -> +7 天
    第 3 次連續答對 -> +14 天（同時視為 Mastered）
    第 4 次(含)以後 -> +30 天

Mistake 狀態（Active / Learning / Mastered）也由 consecutive_correct 與
mastered 旗標推導出來，不另外用一個欄位存狀態字串，避免兩份資料可能互相矛盾。
"""

from datetime import date, timedelta

WRONG_INTERVAL_DAYS = 1

CORRECT_INTERVAL_DAYS_BY_STREAK = {
    1: 3,
    2: 7,
    3: 14,
}
CORRECT_INTERVAL_DAYS_BEYOND = 30
"""streak 超過表格列出的階段後，固定用這個間隔。"""

MASTERED_STREAK_THRESHOLD = 3
"""連續答對達到這個次數，視為 Mastered。"""


def next_review_after_wrong(today: date) -> tuple[date, int]:
    """答錯後的 (next_review_due, 新的 consecutive_correct)：永遠是 today+1 天、streak 歸零。"""
    return today + timedelta(days=WRONG_INTERVAL_DAYS), 0


def next_review_after_correct(today: date, previous_consecutive_correct: int) -> tuple[date, int]:
    """答對後的 (next_review_due, 新的 consecutive_correct)。"""
    new_streak = previous_consecutive_correct + 1
    interval_days = CORRECT_INTERVAL_DAYS_BY_STREAK.get(new_streak, CORRECT_INTERVAL_DAYS_BEYOND)
    return today + timedelta(days=interval_days), new_streak


def compute_next_review(today: date, previous_consecutive_correct: int, is_correct: bool) -> tuple[date, int]:
    """依這次作答結果算出更新後的排程：回傳 (next_review_due, new_consecutive_correct)。"""
    if is_correct:
        return next_review_after_correct(today, previous_consecutive_correct)
    return next_review_after_wrong(today)


def is_due(today: date, next_review_due: date | None) -> bool:
    """next_review_due 是否已經到期（<= today）。從未排程過（None）一律視為到期。"""
    if next_review_due is None:
        return True
    return next_review_due <= today


def is_mastered(consecutive_correct: int) -> bool:
    return consecutive_correct >= MASTERED_STREAK_THRESHOLD


def classify_mistake_status(mastered: bool, consecutive_correct: int) -> str:
    """Active / Learning / Mastered 三態，供 UI 顯示。

    - Mastered：已手動標記已掌握，或連續答對次數達到門檻。
    - Learning：還沒到 Mastered，但已經開始答對（streak > 0）。
    - Active：剛答錯或近期仍持續答錯（streak == 0 且未標記已掌握）。
    """
    if mastered or is_mastered(consecutive_correct):
        return "Mastered"
    if consecutive_correct > 0:
        return "Learning"
    return "Active"
