# Certification Sources（M9 研究來源紀錄）

這份文件記錄 M9 為了建立 [`docs/certification-objective-map.md`](certification-objective-map.md) 而查證過的所有來源，包含**成功讀到內容的**、**技術上讀不到的**、以及**明確排除不採用的**。目的是讓之後任何人（包含未來的 Claude session）能重現或重新驗證這次調查，而不是憑空相信一份 mapping 文件。

**調查日期：2026-08-26。** MongoDB 的認證頁面會改版、Study Guide 內容會更新，這份紀錄只代表這個日期查到的狀態。

---

## 重大技術限制（必須先說明）

MongoDB 官方的 Study Guide 實際內容全部託管在 `learn.mongodb.com`，這是一個 **JavaScript 渲染的單頁應用（SPA）**。這次調查使用的 WebFetch 工具會把頁面轉成文字再讀，但對這個網域**只能抓到 `<title>`，抓不到實際渲染後的課程內容**（例如 objective 清單、模組大綱）。這件事在下列每一個 `learn.mongodb.com` 連結上都重現過，不是單一次失敗。

**實務影響**：這份 mapping **無法**是「我直接讀了官方 Study Guide 逐字轉錄」的結果。它是根據：(1) 少數幾個能正常讀取內容的官方頁面（`mongodb.com` 主網域、`mongodb.com/community/forums`）、(2) 官方論壇裡使用者/員工貼出的片段引用、(3) 多個非官方二手來源彼此交叉比對後的合理推測，三者組合出來的**盡力重建版本**，不是官方逐字稿。凡是無法從第 (1)(2) 類來源直接證實的內容，在 mapping 裡一律標示 `NEEDS_VERIFICATION`。

**建議**：如果你（使用者）能用真的瀏覽器登入 `learn.mongodb.com/learn/course/mongodb-associate-dba-exam-study-guide`，把實際的 objective 清單貼給我，我可以把這份 mapping 從「盡力重建」升級成「官方逐字對照」。

---

## 官方來源（能讀到內容，可信度較高）

### 1. MongoDB Professional Certification 總覽頁

- **URL**：https://www.mongodb.com/resources/services/mongodb-professional-certification
- **Purpose**：官方對「Developer / DBA 認證」整體格式與涵蓋主題的說明
- **Accessed**：2026-08-26
- **可直接讀到內容**：是
- **Observed（直接引用原文）**：
  - "Exams are conducted online and last 90 minutes, with questions formatted as multiple choice"
  - "We offer professional certification for both Developers and DBAs"
  - "We hold exam periods on a monthly basis – check the schedule at MongoDB University"
  - 涵蓋主題列表："MongoDB's design philosophy and architecture, CRUD operations, data modeling, indexing and performance, aggregation, replication, sharding"
- **Important Notes**：
  - 這個列表看起來是 Developer + DBA **共用**的主題總覽，不確定是否為 DBA 專屬、也不確定是否完整（例如沒提到 Security、Backup、Server Administration，但其他來源都指出這些是 DBA 考試會考的）
  - 沒有列出題數、及格分數、有效期限

### 2. MongoDB Developer Community Forums — C100DBA 討論串（員工回覆）

- **URL**：https://www.mongodb.com/community/forums/t/c100dba-mongodb-certified-dba-associate-exam/95637
- **Purpose**：查證題數/時限，確認是否有官方員工回覆
- **Accessed**：2026-08-26
- **可直接讀到內容**：是
- **Observed**：
  - 原始回覆作者：**Kanika Singla（標註為 MongoDB staff）**，發文日期 **2019-08-07**
  - 原文引用："There will be 60 questions to be answered in 90 minutes without any negative marking."
  - 建議準備課程：M001（MongoDB Basics）、M103（Cluster Administration）、M201（MongoDB Performance）、M310（MongoDB Security）、M312（Diagnostics & Debugging）
- **Important Notes（非常重要）**：
  - **這篇貼文是 2019 年的，討論的認證代號是「C100DBA」（MongoDB Certified DBA Associate）**，跟我們專案 `config/exam_profile.json` 裡現在的 `exam_name`「MongoDB Associate Database Administrator」**可能不是同一張認證**（見下方 Official Source Conflict）。
  - 60 題這個數字**極可能是舊版 C100DBA 的格式，不能直接當作現行 Associate Database Administrator 考試的題數**。

### 3. MongoDB Developer Community Forums — DBA Practice Questions and Exam Objectives 討論串

- **URL**：https://www.mongodb.com/community/forums/t/dba-practice-questions-and-exam-objectives/252545
- **Purpose**：查證 Study Guide 是否有正式編號的 objective 結構
- **Accessed**：2026-08-26
- **可直接讀到內容**：是
- **Observed**：
  - 原始發文者：Marcus_Peck，**2023-11-07**
  - 原文引用（考生直接引用 Study Guide 裡的 objective 編號與文字）：
    - **"1.4 Identify the function of sharding"**
    - 提到考生認為 "exam objective 2.17 是 2.1 的重複"（代表至少存在到 2.17 這麼多編號的 objective）
    - 提到 "3.1 on index performance"（3.1 跟 index performance 有關）
  - MongoDB 員工（Heather_Davis）回覆：請考生把問題寄到 `certification@mongodb.com`，**沒有在論壇上公開完整 objective 清單**
- **Important Notes**：
  - 這證實officialStudy Guide **確實用「Domain.Objective」編號**（例如 1.4、2.1、2.17、3.1），這個結構本身是可信的
  - 但完整的 objective 清單內容，MongoDB 自己選擇不公開列在論壇上，而是導向私人信箱——代表這份清單目前無法單靠公開網頁爬梳取得完整內容
  - 這則討論是 2023 年的，這中間 MongoDB 有重整過認證體系（見下方 Official Source Conflict），這個編號結構是否仍是現行版本的結構，也需要人工再確認

### 4. `university.mongodb.com/exam/guide`（舊連結，已重導向）

- **URL**：https://university.mongodb.com/exam/guide → 308 重導向到 `https://learn.mongodb.com/catalog?query=exam%20aid`
- **Purpose**：2019 年論壇貼文裡提到的「官方 Study Guide」連結
- **Accessed**：2026-08-26
- **可直接讀到內容**：否（重導向到 learn.mongodb.com 的 SPA，一樣讀不到內容）
- **Important Notes**：這個連結本身已死，代表 MongoDB 至少重整過一次網站架構，跟「2019 年 C100DBA 格式可能已經過時」的推測互相印證。

---

## 官方來源（讀不到內容，記錄下來避免重複嘗試）

| URL | 嘗試方式 | 結果 |
|---|---|---|
| `learn.mongodb.com/pages/mongodb-associate-database-administrator-exam` | WebFetch | 只拿到 `<title>` |
| `learn.mongodb.com/learn/course/mongodb-associate-dba-exam-study-guide/main/mongodb-associate-dba-exam-study-guide` | WebFetch | 只拿到 `<title>` |
| `learn.mongodb.com/courses/database-administrator-certification-exam` | WebFetch | 只拿到 `<title>` |
| `www.mongodb.com/certification` | WebFetch | HTTP 404 |
| `web.archive.org/web/...`（嘗試找歷史快照） | WebFetch | 工具本身回報無法存取 `web.archive.org` |

## 非官方來源（不能當 Ground Truth，僅供交叉比對／不確定資訊參考）

依使用者指示，以下**不能**作為 official objective mapping 的依據，M9 沒有引用它們的具體題目或答案內容，只用來交叉比對「高層次主題清單是否一致」：

- Udemy 課程頁（多筆，聲稱 66 題）
- SkillCertPro、ValidExamDumps、Study4Exam、DumpsBase、Pass4Success、CertsHero（題庫網站，聲稱 132 題、90% 通過率等各種數字，彼此不一致，且都明確屬於 exam dump 性質）
- DataCamp Blog（`datacamp.com/blog/mongodb-certification`）——非官方第三方教育部落格，不是 dump，但也不是 MongoDB 官方文件。內容跟官方 professional-certification 頁面高度重疊（"Philosophy and features, CRUD operations, indexing, server administration, monitoring, security, replication, and backup and recovery"），可能是基於官方頁面整理，但無法排除是自行歸納。**只用來當作「這幾個主題名稱很可能是對的」的旁證，不單獨採信其未經官方頁證實的細節**（例如題數、及格分等它自己也承認沒有列出）
- 各類 "MongoDB Certification 2026" 排名/介紹網站（TrueCert 等）

---

## Official Source Conflict（正式記錄矛盾）

### 衝突一：考試名稱／版本

- 2019 年官方論壇員工回覆討論的是 **"MongoDB Certified DBA Associate (C100DBA)"**
- 2024 年前後（依 WebSearch 綜合搜尋結果推測，**未經我直接讀到官方公告逐字確認**）MongoDB 重整認證體系，目前 `learn.mongodb.com` 上、以及我們專案 `config/exam_profile.json` 使用的名稱是 **"MongoDB Associate Database Administrator"**（沒有 C100DBA 這個代號）
- **無法確認**這兩者是「同一張考試改名」還是「完全換了一套考試」
- **專案目前採用**：`exam_name = "MongoDB Associate Database Administrator"`（現行名稱），因為這是目前 `learn.mongodb.com` 上實際在賣、在考的認證。C100DBA 相關資訊（例如 60 題）**保留記錄但不採信為現行格式**。

### 衝突二：題數

| 來源 | 題數 | 可信度 |
|---|---|---|
| 官方論壇員工回覆（2019，C100DBA） | 60 題 | 官方但**可能是舊版考試**，時效存疑 |
| 我們專案現有 `config/exam_profile.json` | 75 題 | **這次調查追不到這個數字最初的出處**，很可能是 M7 開發時未經官方查證的估計值 |
| Udemy 課程頁描述（非官方） | 66 題 | 不採信，僅供參考 |
| 付費題庫網站（非官方，聲稱 2026-06 更新） | 132 題 | 不採信，且跟其他所有數字差異過大，可信度最低 |

- **本專案目前決定**：`config/exam_profile.json` 的 `question_count` **暫時維持 75**，但把它的 `certification_relevance` 標成 `NEEDS_VERIFICATION`，因為沒有任何官方來源證實 75 這個數字。**這不是「確認 75 是對的」，而是「維持現狀、不要沒有根據地換成另一個一樣沒根據的數字」**。M7 的 `question_count = min(configured, available)` 設計本來就是為了在題數不確定/題庫不足時仍然誠實運作，這個設計本身不受這個衝突影響。
- 建議後續行動：使用者本人登入 `learn.mongodb.com` 報名頁面查看實際列出的題數，或寫信到 `certification@mongodb.com` 詢問，才能真正解決這個衝突。

### 衝突三：Domain 數量與名稱

不同來源對「有幾個 domain、叫什麼名字」講法不完全一致：

- 官方 professional-certification 頁面（DBA/Developer 共用列表）：Philosophy and features, CRUD operations, data modeling, indexing and performance, aggregation, replication, sharding（7 項，未區分是否 DBA 專屬）
- 2019 論壇貼文建議的準備課程對應：MongoDB Basics、Cluster Administration、MongoDB Performance、MongoDB Security、Diagnostics & Debugging（5 門課，對應到 C100DBA，可能是舊版範圍）
- WebSearch 多次綜合摘要（非直接讀到的頁面內容，二手整理）反覆提到 "Philosophy & Features, CRUD, Application Administration, Indexing and Performance, Server Administration, Replication, Sharding" 這組七項

**結論**：Security、Backup & Recovery、Monitoring/Diagnostics 這幾個項目，在「官方 professional-certification 頁面」跟「二手整理」之間時有時無——不確定是被歸類成某個大 domain 底下的 objective，還是真的不是獨立 domain。這點在 [`certification-objective-map.md`](certification-objective-map.md) 裡標成 `NEEDS_VERIFICATION`，沒有自己選一個版本刪掉另一個。

---

## 總結：這次調查能確認 / 不能確認什麼

**能確認（有直接讀到的官方原文佐證）**：
- 考試形式：線上、Multiple Choice、90 分鐘
- 每月開放考試
- 費用 $150 USD（DataCamp 提到，且與其他來源沒有衝突，但嚴格說這條不是我直接從官方頁讀到的，列為中信度）
- Study Guide 確實採用「Domain.Objective」的編號系統（例如 1.4、2.1、3.1）
- 「Sharding」是官方 Study Guide 裡明確存在的 objective（1.4 "Identify the function of sharding"）

**不能確認（找不到直接官方原文，只能標記 NEEDS_VERIFICATION）**：
- 完整的 domain/objective/subtopic 清單逐字內容
- 現行版本的實際題數
- 是否有官方及格分數、以及數字是多少
- 各 domain 的配分比重
- 認證有效期限
