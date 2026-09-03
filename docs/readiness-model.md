# Readiness Model（M15）

**這份文件說明 `app/services/readiness.py` 的每一個訊號、權重、信心度、gate、降級規則的設計理由。程式碼本身不解釋「為什麼」，這份文件才解釋「為什麼」。**

在讀這份文件之前，請先讀 [`certification-readiness-evidence.md`](certification-readiness-evidence.md)：MongoDB 官方沒有公開及格分數、Domain 配分比重、或「準備好了沒」的官方判定標準。因此下面**每一個數字都是 `INTERNAL_HEURISTIC`（本專案自訂的內部啟發式規則），不是官方公式**，不能被理解成「MongoDB 說你要達到這個分數才會過」。

## 核心原則：Coverage / Exposure / Mastery 是三件不同的事

- **Coverage（題庫覆蓋度）**：`curriculum/certification_objectives.json` 裡的 31 個官方 objective，有幾個至少有一題對應。這是題庫本身的完整度，跟使用者表現無關，維持顯示在 Dashboard KPI 卡片（`app/services/curriculum.py`，M10/M11 就有）。
- **Exposure（涉獵度）**：使用者實際攻讀過幾個 Domain / Objective（不管對錯，只看有沒有做過）。
- **Mastery（掌握度）**：使用者在攻讀過的範圍裡，表現是否穩定良好。

Readiness Engine 只處理後兩者（Exposure、Mastery），完全不把 Coverage 當成使用者的分數來源——Coverage 100% 只代表題庫夠完整，不代表使用者已經學會了。

## 四個進入加權總分的訊號

| Signal | Weight | 資料來源 | 說明 |
|---|---|---|---|
| **Mastery** | 40% | 重用 `app/services/weakness.py` 的 `compute_weakness_score()` | 每個 Domain 各自算一個 weakness_score，再取「有攻讀過的 Domain」的平均值，轉成 `100 - 平均 weakness_score`。**沒有另外重算正確率**——這就是 Practice Accuracy，只是用既有 Weakness Engine 算出來而已 |
| **Mock Exam** | 25% | `quiz_sessions`（`mode='mock_exam' AND finished_at IS NOT NULL`） | 最近至多 5 場的平均分數。少於 3 場時，這個訊號依然會被納入分數計算（不會整個消失），但下面的「Mock Exam Ceiling Gate」會讓 level 封頂在 Nearly Ready |
| **Exposure** | 20% | 攻讀過的 Domain 數 / 10 | 純粹「碰過幾個 Domain」，不看對錯 |
| **Review Discipline** | 15% | `mistake_book`（mastered 比例 + overdue 數量） | 唯一跟「正確率」無關的獨立訊號，衡量「有沒有跟上自己的複習排程」 |

四個權重合計 1.0，`tests/test_readiness.py::test_review_signal_and_mastery_signal_are_independent` 驗證這件事。

### 為什麼不是 Practice Accuracy / Domain Consistency / Weakness / Mistake Book 各自獨立加權？

因為它們幾乎是**同一份 `quiz_session_answers` 資料的不同投影**：

- Practice Accuracy = 整體正確率
- Domain Consistency = 依 Domain 分組後的正確率
- Weakness（M5 既有引擎）= 依 Topic 分組、疊加「近期表現」與「重複答錯」的正確率
- Mistake Book 的「重複答錯次數」= Weakness Engine 的 `repeat_wrong_ratio` 已經在用的同一份資料

如果把這四個都各自當成一個獨立加權的 signal，同一批「你答對了幾題」的事實會被算 3-4 次，讓總分虛高或虛低（等於變相把某個因素的權重乘了 3-4 倍而不自知）。

**解法**：只留一個「Mastery」signal（用既有 Weakness Engine 的公式，在 Domain 層級彙總），並且把 Domain 一致性從「加分項」改成「gate」（見下面 Critical Weakness Gate）——這樣「某個 Domain 特別弱」這件事只會影響 level 一次（降級），不會同時又拉低 Mastery 分數、又拉低 Domain Consistency 分數、又拉低 Weakness 分數。Mistake Book 的角色也重新定義成純粹的「複習紀律」（overdue 有多少、已掌握比例多高），跟正確率完全脫鉤，才有資格當一個真正獨立的第四個 signal。

## Confidence（信心度）

```
attempted_confidence = min(總作答題數 / 100, 1.0)
domain_confidence     = 攻讀過的 Domain 數 / 10
mock_confidence        = min(Mock Exam 場次 / 3, 1.0)

confidence = (attempted_confidence + domain_confidence + mock_confidence) / 3
```

`confidence >= 0.75` → High，`>= 0.4` → Medium，其餘 → Low。三個子訊號各自代表「量夠不夠」「廣度夠不夠」「有沒有實戰模擬經驗」，同樣是 INTERNAL_HEURISTIC。

## Gates（不是加分，是門檻/降級）

Gate 的套用順序（`app/services/readiness.py::_apply_gates`）：

1. **Insufficient Evidence 底線**：總作答 < 15 題 → 直接判定 `Insufficient Evidence`，完全不計算分數對應的 level（分數本身還是會算出來，只是 level 被覆蓋）。
2. **Minimum Evidence Gate**：總作答 < 30 題，或攻讀過的 Domain < 5 個 → level 封頂在 `Developing`，不論分數多高。
3. **Mock Exam Ceiling Gate**：Mock Exam 場次 < 3 場 → level 封頂在 `Nearly Ready`，不能到 `Ready`（沒有實戰模擬證據，不能宣稱「準備好了」）。
4. **Critical Weakness Gate**：任何攻讀量 ≥ 5 題的 Domain，被 Weakness Engine 判定為 `Weak` → level 直接降一級（`Ready`→`Nearly Ready`、`Nearly Ready`→`Developing`……），不論其他 Domain 表現多好。這是刻意設計成「不能被總平均掩蓋」的機制：即使整體 90% 正確率，只要有一個 Domain 是 40%，也不能是 Ready。

## Level 對照

原始分數（套用 gate 前）：

```
score >= 82   → Ready
score >= 62   → Nearly Ready
score >= 40   → Developing
score <  40   → Not Ready
```

套用上面 4 個 gate 後才是最終顯示的 level。`gate_notes` 欄位會明確列出「這次 level 是被哪個 gate 影響的」，不是黑箱。

## Objective-Level 與 Certification Relevance Weight

Objective 層級的 attempted/correct 一樣重用 `compute_weakness_score()`（同一個公式，只是分組粒度改成 objective_id），所以「只答 1 題就 100% 正確」不會被當成高信心的 Strong——這是 Weakness Engine 內建的 sample-size 信心衰減（`MIN_SAMPLES_FOR_CONFIDENCE`），不需要另外寫一套。

`certification_relevance`（`exam_objective` > `official_learning_path` > `supporting_documentation` > `NEEDS_VERIFICATION`）**只用來排序 risks/recommendations 該優先顯示哪個弱 objective**，完全不影響任何分數計算。`NEEDS_VERIFICATION` 的 objective 即使被列為風險，也不會被當成「確定會考」，UI 會忠實顯示它的 `certification_relevance` 是 Unverified。

Objective 層級的結果**不會**再疊加進總分——總分只用 Domain 層級的 Mastery，避免同一份資料在 Topic/Domain/Objective 三個粒度上被算三次。

## Recommendation 生成邏輯

全部從實際算出來的 signal 產生，不是罐頭句子：

1. 有 overdue 複習 → 「Complete N overdue Daily Review question(s).」
2. 最弱的 1-2 個 Domain（Weak/Moderate 且有攻讀過）→ 「Practice {domain} — current accuracy {X}%.」
3. 完全沒攻讀過的 Domain → 「Attempt at least a few practice questions in: {list}.」
4. Mock Exam 場次 < 3 → 「Take a full Mock Exam under timed conditions.」
5. 最弱的 1-2 個 objective（依 certification_relevance 優先排序）→ 「Revisit {objective_id} ({topic}) — {X}% accuracy so far.」

最多顯示 6 條，依嚴重程度排序。

## Checklist

```
✓/✗ All 10 domains attempted
✓/✗ No critical weak domain
✓/✗ At least 3 full mock exams completed
✓/✗ No overdue Daily Review items
```

四項全部從既有資料算出，跟 level/score 分開顯示——即使 level 因為某個 gate 被卡住，checklist 也能清楚說明「還缺哪一項」。
