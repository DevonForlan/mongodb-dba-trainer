# Practical DBA Labs（M16/M17）架構、Docker 設定、重設與疑難排解

給人（也給下一個接手的 Claude Code session）看的說明文件，涵蓋 Command Trainer、
Lab Framework、以及三個 Docker Lab 環境（Replica Set / Security / 三個 Lab
共用的 Backup & Performance）。

## 1. 這是什麼、不是什麼

- **不是**認證題庫的延伸。Command Trainer（情境式指令練習）與 Lab Framework
  （對著真的 MongoDB 動手做）跟 `questions`/`quiz_sessions`/`mistake_book` 完全
  分開，各自有獨立的資料表（`command_trainer_attempts`/`lab_progress`），不會
  被 Weakness/Dashboard/Readiness 讀到，也不會互相污染統計。
- **不是**正式的 production 教材，是本機、單人使用的練習環境。所有 Docker
  MongoDB 都是本機容器，沒有任何一個 Lab 會連到公司/客戶的真實 MongoDB。
- **`database/trainer.db` 永遠不會被任何 Lab 的 reset 動作刪除或修改**——
  trainer.db 是這個工具本身的學習進度資料庫，跟 Lab 裡操作的 MongoDB 資料
  是兩個完全獨立的儲存。

## 2. 系統組成

```
command_trainer/*.json          ← M16A 情境題來源（Replica Set/Server/Diagnostics/
                                   Users & Roles/Index & Query/Backup，30 題）
app/services/command_trainer.py ← 載入、判分、統計
app/routers/command_trainer.py  ← /api/command-trainer/*

labs/*.json                     ← M16B/M17 Lab 定義（見下方 schema）
app/services/lab_engine.py      ← 讀 labs/*.json、跑 validation、記 lab_progress
app/routers/labs.py              ← /api/labs/*

docker/replica-set/             ← M16C/M17A/M17C 共用：3-node MongoDB replica set
app/services/docker_lab.py      ← 控制上面這個 replica set（docker CLI subprocess）
app/routers/docker_lab.py       ← /api/docker-lab/*

docker/security-lab/            ← M17B 專用：獨立的單節點 MongoDB（--auth 啟動）
app/services/security_lab_docker.py ← 控制上面這個獨立環境
app/routers/security_lab_docker.py  ← /api/security-lab-docker/*

app/static/labs.html            ← Lab 目錄（Command Trainer 入口 + 4 個 Lab 卡片）
app/static/command-trainer.html ← Command Trainer 作答頁
app/static/lab-runner.html      ← 通用的逐步驟 Lab 執行頁（4 個 Lab 共用同一份頁面）
```

## 3. 為什麼有兩個獨立的 Docker 環境

M16C（Replica Set 練習）、M17A（Backup/Restore）、M17C（Performance）共用同一個
3-node replica set（`docker/replica-set/`），因為它們都只需要「一般連線就能操作」
的 MongoDB，不需要驗證帳密。

M17B（Security & Access Control）需要示範**真的**認證失敗、授權失敗、SCRAM，
這代表這個 MongoDB 節點必須從一開始就用 `--auth` 啟動。如果把 `--auth` 直接
加到共用的 replica set 上，會讓 M16C/M17A/M17C 裡每一個既有、已測試過的
mongosh/mongodump/mongorestore 呼叫都需要額外帶使用者名稱密碼，牽動範圍與
風險不成比例——所以 M17B 用了完全獨立的第二個 Docker 環境
（`docker/security-lab/`，單一節點，`--auth` 啟動，port 27217）。

兩個環境的 compose project、container、volume、port 完全不重疊，`docker compose
down -v` 在其中一個環境執行，不會影響另一個。

| 環境 | Compose Project | Container | Port | 用途 |
|---|---|---|---|---|
| Replica Set Lab | `dba-trainer-lab` | `dba-trainer-mongodb1/2/3` | 27117/27118/27119 | M16C, M17A, M17C |
| Security Lab | `dba-trainer-security-lab` | `dba-trainer-security` | 27217 | M17B |

Port 都刻意跟預設的 27017 錯開，降低跟本機既有 MongoDB 安裝衝突的機率。

## 4. Lab 定義 Schema（`labs/*.json`）

```json
{
  "lab_id": "replica-set-lab",
  "title": "...",
  "domain": "Replication",
  "difficulty": "medium",
  "objectives": ["..."],
  "prerequisites": ["..."],
  "requires_docker": true,
  "docker_backend": "replica-set",
  "steps": [
    {
      "step_id": "identify-primary",
      "title": "1. ...",
      "instructions": ["..."],
      "hints": ["..."],
      "expected_outcome": "...",
      "validation": { "type": "status_check", "check": "exactly_one_primary" },
      "action": null
    }
  ]
}
```

- `docker_backend`：`"replica-set"`（預設）或 `"security"`，決定 `action` 要
  對哪個 Docker 環境下、用哪個 Python 模組執行。
- `action` 依 backend 有不同形式：
  - replica-set + 字串（`"step_down_primary"`/`"stop_node"`/`"start_node"`）：
    對應 `docker_lab.py` 的 M16C 專用函式。
  - replica-set + 物件 `{"kind": "mongosh"|"tool", "js"/"tool"+"args": ...}`：
    通用命令執行；`container` 可省略或寫 `"primary"`，執行當下動態解析目前的
    Primary（因為 M16C 的 step-down 練習可能已經讓 Primary 換過人）。
  - security + 物件 `{"kind": "mongosh_root"|"mongosh_user", ...}`：分別用
    bootstrap 的 root 帳號，或指定的一般使用者帳密連線執行。
- `validation.type` 四種：
  - `status_check`/`config_check`：純讀（`rs.status()`/`rs.conf()`），不需要
    `action`。
  - `docker_action`：驗證就是看 `action` 本身有沒有成功。
  - `command_check`：檢查 `action` 執行後的文字輸出（合併 stdout+stderr），
    `check` 可以是：
    - `success_contains`（預設）：指令要成功，且輸出包含 `expect`。
    - `failure_contains`：指令要**失敗**，且失敗訊息包含 `expect`——專門給
      「刻意示範認證/授權失敗、重複鍵衝突」這種步驟用，失敗本身就是預期的
      教學結果。
  - `manual_confirm`：沒有可自動驗證的狀態，純引導式/概念性步驟（例如
    「authentication considerations」「SCRAM basics」），使用者讀過、按下
    「Run This Step」即視為完成。
- **個別 step 的完成狀態刻意不落地存 DB**——那只是「這次操作處理到第幾步」的
  暫時 UI 狀態，交給前端頁面自己記住（例如 replica-set-lab 的 step 4 記下的
  `previous_primary`，傳給 step 6 驗證用）。資料庫的 `lab_progress` 表只記錄
  「這個 Lab 整體有沒有開始/完成過幾次」。

## 5. 如何啟動一個 Docker Lab

前提：本機安裝 Docker Desktop（或其他提供 `docker`/`docker compose` CLI 的
環境）且正在執行中。

1. 開啟 `labs.html`，點進任一個 Lab（例如 Replica Set Operations Lab）。
2. 頁面上的「Docker Lab Environment」卡片點「Start Lab」——這會執行
   `docker compose -p <project> -f <compose 檔> up -d`。
   - Replica Set Lab 額外有一個 `mongo-init` one-shot service，會在三個節點都
     healthy 之後自動執行 `rs.initiate()`（idempotent，重複執行不會報錯）。
   - Security Lab 靠官方 `mongo` image 的 `MONGO_INITDB_ROOT_USERNAME`/
     `MONGO_INITDB_ROOT_PASSWORD` 環境變數自動 bootstrap 一個 root 帳號
     （`labadmin`/`labadminpass123`，純本機示範用假帳密）。
3. 點「Refresh Status」確認狀態（Replica Set Lab 會顯示 Primary/Secondary；
   Security Lab 只顯示容器是否 Running）。
4. 依序點每個 step 的「Run This Step」。

## 6. Reset：三種不同的「重設」，不要混淆

| 動作 | 影響範圍 | 會不會動到 trainer.db |
|---|---|---|
| Lab 頁面的「Reset My Progress」 | 只清除 `lab_progress` 表裡這個 lab 的一列紀錄 | 不會（`database/trainer.db` 本身沒被刪，只是它裡面的一列被清空） |
| Lab 頁面的「Reset Docker Environment」 | `docker compose down -v`，只刪除**這個 lab 自己**的 named volume | 完全不會——這是另一個容器裡的資料，跟 trainer.db 是不同的檔案 |
| 手動刪除 `database/trainer.db` | 刪掉整個學習進度（題庫作答紀錄、Mock Exam 歷史等） | 這就是在動 trainer.db 本身，跟 Lab 完全無關，不應該用來「重設 Lab」 |

**進行任何 Lab schema/migration 相關操作前，務必比照 M11-M16 的既有慣例**：
先 `cp database/trainer.db database/trainer.db.bak-<timestamp>-pre-mXX` 再執行
migration。

## 7. 疑難排解

**「Docker Unavailable」一直顯示**
確認 Docker Desktop 真的在跑（`docker info` 在終端機能成功回應）。這個專案的
每一個 Docker 相關端點在 Docker 沒開時都回傳結構化的
`{"docker_available": false, ...}` / `{"ok": false, "error": "..."}`，不會是
HTTP 500——如果看到 500，那是 bug，不是預期行為。

**Port 已經被佔用（27117/27118/27119/27217）**
這幾個 port 刻意跟預設的 27017 錯開，但如果本機剛好也有其他服務用到這個範圍，
可以直接編輯對應的 `docker-compose.yml`，把 `"27117:27017"` 這類左邊的 host
port 換成別的數字即可（右邊的 27017 是容器內部 port，不用改）。

**Replica Set 一直選不出 Primary / rs.status() 顯示 NOT_INITIATED**
確認 `mongo-init` 這個 one-shot container 有成功跑完（`docker logs
dba-trainer-mongo-init`）。如果三個節點還沒完全 healthy 就被查詢，`rs.status()`
會暫時看不到任何角色，屬於正常的啟動時序，稍等幾秒再按一次「Refresh Status」。

**mongodump/mongorestore 找不到 Primary（"No Primary found"）**
代表 Replica Set Lab 目前真的沒有 Primary（可能還在選舉中，或三個節點都沒起來）。
mongodump/mongorestore 這類寫入/讀取操作在 M17A/M17C 裡刻意設計成**動態解析
目前的 Primary**（不寫死某個節點），所以只要等 Primary 選出來，重新按一次
「Run This Step」就會自動抓到正確的節點。

**想徹底重新開始某個 Docker Lab（連 volume 都不要）**
點該 Lab 頁面的「Reset Docker Environment」，或手動執行：
```bash
docker compose -p dba-trainer-lab -f docker/replica-set/docker-compose.yml down -v
docker compose -p dba-trainer-security-lab -f docker/security-lab/docker-compose.yml down -v
```
這兩行分別只影響各自的 Lab 環境，彼此獨立，也完全不會碰 `database/trainer.db`。

**這個開發環境本身沒有 Docker，怎麼確定程式是對的？**
`app/services/docker_lab.py`、`app/services/security_lab_docker.py`、
`app/services/lab_engine.py` 的每一條「Docker 不可用」路徑都在 pytest 裡對著
真實環境驗證過（這個環境本身就沒有 Docker daemon），不是用 mock 假裝；四種
`validation.type` 的判斷邏輯也都是用純函式測試覆蓋（餵進假造的
`rs.status()`/`rs.conf()`/指令輸出，驗證判斷結果）。但 3-node replica set
真正初始化、選舉、mongodump/mongorestore 實際落地、Security Lab 的
`--auth` 啟動流程，都**還沒有在真的有 Docker 的機器上跑過一次端對端驗證**——
這是已知限制，見 `docs/milestones.md` 的 M16/M17 條目。
