# Certification Readiness — Official Evidence Review（M15）

這份文件只回答一件事：**MongoDB 官方有沒有公開「通過門檻」相關的規則？** 在寫任何 Readiness 公式（`app/services/readiness.py`、[`readiness-model.md`](readiness-model.md)）之前，必須先誠實列出官方到底說了什麼、沒說什麼、以及不同來源之間有沒有衝突。

**調查日期：2026-08-31。** 這是 [`certification-sources.md`](certification-sources.md)（M9，2026-08-26 調查）的延伸調查，M9 當時的搜尋重點是「Domain/Objective 結構」，沒有針對「及格分數」「配分比重」「準備度建議」這幾個問題做過專門搜尋。這次調查專門補這四個問題，M9 既有的結論（考試形式、Domain.Objective 編號系統存在、Sharding/Index-Query-Performance 是唯二確認的 `exam_objective`）維持不變、不重複列出。

## 可信度分級（沿用 M9 的四級分類，這是本專案自訂的分類法，不是 MongoDB 官方用語）

| 分級 | 意思 |
|---|---|
| `CONFIRMED_OFFICIAL` | 有官方原文（MongoDB 網域頁面、或 MongoDB 員工在官方論壇上的具名回覆）直接證實 |
| `OFFICIAL_BUT_AMBIGUOUS` | 官方來源有觸及，但內容不完整、含糊、或這次調查工具技術上讀不到完整內容 |
| `NOT_OFFICIALLY_SPECIFIED` | 找不到任何官方來源對這件事做出具體規定 |
| `INTERNAL_HEURISTIC` | 這是本專案（`app/services/readiness.py`）自己訂的數字，跟 MongoDB 官方完全無關 |

---

## 問題一：官方 Passing Score（及格分數）

### 結論：`NOT_OFFICIALLY_SPECIFIED`——而且是「官方明確表態不公開」，不是「還沒查到」

**直接引用（CONFIRMED_OFFICIAL）**：

> "In keeping with certification industry best practices, MongoDB has opted not to publish exam scores or passing scores. We will continue to offer examinees a `pass/fail` result and topic-level performance percentages."
>
> — **Kushagra Kesav**（標註為 MongoDB staff），2023-01-06，[MongoDB Developer Community Forums — "Certification Exam Passing Score"](https://www.mongodb.com/community/forums/t/certification-exam-passing-score/207210)

另一則官方回覆佐證同一立場：

> "To protect exam security, we do not offer re-reviews of exams but we do offer a score breakdown showing performance percentages per topic area post exam."
>
> — **Carol Dibert**（標註為 MongoDB staff），2024-04-26，[MongoDB Developer Community Forums — "What is the minimum score required to pass the mongodb associate developer certification?"](https://www.mongodb.com/community/forums/t/what-is-the-minimum-score-required-to-pass-the-mongodb-associate-developer-certification/274517)

WebSearch 額外找到一則**看似官方**的說明頁面（[`10geneducation.zendesk.com` — "How are Exams Scored?"](https://10geneducation.zendesk.com/hc/en-us/articles/31457186336269-How-are-Exams-Scored)，MongoDB University 的 Zendesk 網域），但這次調查**直接 WebFetch 這個頁面回傳 HTTP 403**，讀不到原文，只能引用 WebSearch 摘要出的內容——摘要描述「及格分數由 psychometrician（心理計量學家）做統計分析決定，每次考試的及格分數依統計資料而異，MongoDB 不公開實際門檻百分比」。**這段內容標記 `OFFICIAL_BUT_AMBIGUOUS`**（來源網域可信、但這次調查沒有讀到原始逐字內容，只有二手摘要，跟前兩則有具名員工回覆、可直接引用逐字句子的證據等級不同）。

### Official Source Conflict（正式記錄衝突）

WebSearch 同時大量出現**互相衝突的具體數字**，全部來自非官方付費題庫/練習測驗網站：

| 來源 | 聲稱的及格分數 | 性質 |
|---|---|---|
| Udemy 課程頁 / 類似整理 | "490 / 600 分（80%）" | 非官方，來源不明 |
| 其他二手整理 | "66%" | 非官方，來源不明 |
| 其他二手整理（DBA 專屬） | "70%（每個 practice test）" | 非官方，把「練習測驗建議分數」跟「正式考試及格分數」混為一談 |

**這些數字沒有一個追得到官方出處，而且互相衝突（66% / 70% / 80%）**，跟上面兩則官方員工回覆「MongoDB 不公開及格分數」直接矛盾。依照使用者指示：**官方來源衝突時記錄下來，不自行選一個當真**——本專案**不採用**上述任何一個數字，`app/services/readiness.py` 也**沒有**引用 66%/70%/80% 這幾個數字做任何門檻設定。

論壇上還有一則使用者（非官方、匿名）留言可作旁證（不是證據，只是情境參考）：

> 使用者 **hassan_shahata**，2025-09-21，[MongoDB Developer Community Forums — Associate DBA exam 討論串](https://www.mongodb.com/community/forums/t/need-help-associate-database-administrator-exam-technical-issue-scoring-concern/329091)：自述「整體平均 71% 卻沒通過」。這則貼文**沒有得到任何 MongoDB 員工回覆**（該討論串在 2025-11-20 因逾期無回覆自動關閉）。這只是一個匿名使用者的單一自述經驗，**不能當成證據**，只能作為「及格門檻可能高於 71%」的模糊旁證，本專案不會把這個數字寫進任何程式邏輯。

---

## 問題二：官方 Domain Weighting（配分比重）

### 結論：分兩部分回答——「配分比重存在且官方公開」是 `CONFIRMED_OFFICIAL`，但「實際百分比數字」是 `NOT_VERIFIED_BY_US`（技術限制，不是官方沒公開）

**直接引用（CONFIRMED_OFFICIAL，配分比重確實存在且公開）**：

> "You can see the weighting of each topic in each of our exam study guides."
>
> — **Carol Dibert**（標註為 MongoDB staff），2024-04-26，同一則討論串

這句話**明確證實**：MongoDB 官方 Study Guide 裡確實有列出每個 Domain/Topic 的配分權重百分比，這不是空穴來風。

**但是**：實際的 Study Guide 內容託管在 `learn.mongodb.com`，這是一個 JavaScript 渲染的單頁應用（SPA）——這件事在 M9（`certification-sources.md`）已經記錄過，這次調查重新確認**仍然無法用現有工具讀到內容**，只能拿到頁面標題。也就是說：

- **MongoDB Associate Database Administrator 這張考試、各 Domain 實際配分是多少 %，這次調查依然沒有讀到**。
- 這不是「官方沒公開」，而是「官方公開了，但這次調查的工具技術上進不去那個頁面」——跟問題一（官方明確表態不公開）性質完全不同，必須分開記錄，不能混為一談。

**結論**：`certification_objectives.json` 裡的 31 個 objective **沒有配分權重欄位**，`app/services/readiness.py` 的任何 signal weight（Mastery 40% / Mock Exam 25% / Exposure 20% / Review Discipline 15%）**都跟官方配分比重無關**，純粹是本專案自訂的 `INTERNAL_HEURISTIC`。如果之後使用者能人工登入 `learn.mongodb.com` 把真正的配分比重貼給我，才有機會把這部分從 `NOT_VERIFIED_BY_US` 升級成 `CONFIRMED_OFFICIAL`。

---

## 問題三：官方 Readiness Recommendation（準備度建議）

### 結論：`NOT_OFFICIALLY_SPECIFIED`

這次調查沒有找到任何 MongoDB 官方頁面或員工回覆，針對「怎麼知道自己準備好了」給出具體建議或判定標準（例如「練習題達到 X% 就可以去考試」）。

唯一跟「準備度」沾得上邊的官方事實：**MongoDB 考完後會提供 topic-level performance percentages**（見問題一的引用）——但這是**考後回饋**，不是**考前的準備度門檻建議**，兩者不能混為一談。`app/services/readiness.py` 的所有 level（`Insufficient Evidence` / `Not Ready` / `Developing` / `Nearly Ready` / `Ready`）與對應門檻，全部是 `INTERNAL_HEURISTIC`，MongoDB 從未發布過對應的官方判定邏輯。

---

## 問題四：官方 Minimum Practice Score（建議練習測驗最低分）

### 結論：`NOT_OFFICIALLY_SPECIFIED`

搜尋結果出現多個數字（"練習測驗達 70% 才能去考 DBA"、"建議練習測驗 85% 以上再上場"），全部來自第三方付費練習測驗網站（Udemy、SkillCertPro、CertsHero、gururo 等），**沒有一個是 MongoDB 官方頁面或官方員工的陳述**。這些是「練習測驗廠商自己給的行銷建議」，不是 MongoDB 對「用什麼工具練習」「練到多少分才算準備好」的官方建議。

依照專案規則（見 [`certification-sources.md`](certification-sources.md)），Udemy/SkillCertPro/CertsHero 這類來源本來就在**禁止採信清單**內，這裡只記錄「這些數字存在但互相衝突、且都不是官方」，`readiness.py` 完全不採用。

---

## 總結表

```text
Official passing score:             NOT_OFFICIALLY_SPECIFIED
  （MongoDB 官方員工明確聲明「不公開」，屬於 CONFIRMED_OFFICIAL 的「不公開」政策本身）
  Conflict: 第三方來源聲稱 66% / 70% / 80%（490/600），互相衝突，均不採信

Official domain weighting:          CONFIRMED_OFFICIAL（配分比重「存在且公開」）
                                     但實際百分比數字 NOT_VERIFIED_BY_US（learn.mongodb.com 技術上讀不到）

Official readiness recommendation:  NOT_OFFICIALLY_SPECIFIED
  （只有「考後」topic-level 百分比回饋，沒有「考前」準備度建議）

Official minimum practice score:    NOT_OFFICIALLY_SPECIFIED
  （所有具體數字均來自非官方練習測驗廠商，互相衝突，均不採信）
```

## 對 `app/services/readiness.py` 的直接影響

1. **`app/services/readiness.py` 裡的每一個數字**（`READY_SCORE_THRESHOLD = 82`、`MIN_MOCK_FOR_READY_CEILING = 3`、四個 signal 的權重 40/25/20/15、`CRITICAL_DOMAIN_MIN_SAMPLE = 5` 等）**全部是 `INTERNAL_HEURISTIC`**，沒有一個對應到本文件列出的任何官方數字——因為官方數字根本不存在（問題一明確表態不公開，問題三、四完全沒有官方陳述）。
2. **UI／文件中不能出現**「MongoDB 要求 80% 及格」「官方建議練習測驗要到 70%」這類句子——這會把非官方、互相衝突的第三方數字誤植成官方規則。`readiness.html` 與 `readiness-model.md` 的免責聲明必須維持「這是內部學習指標，不是官方分數，也不是及格機率」的措辭。
3. 如果之後使用者本人能登入 `learn.mongodb.com` 看到真正的 Domain 配分比重，**只有那部分**（問題二）有機會被重新驗證升級；問題一、三、四已經有官方員工明確表態，不會因為讀到 Study Guide 內容而改變結論。
