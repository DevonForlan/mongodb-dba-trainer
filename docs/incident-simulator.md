# Incident Simulator（M18）架構、評分模型、疑難排解

延續 [`docs/practical-labs.md`](practical-labs.md) 的 M16/M17 Docker Lab 基礎建設。
這份文件只涵蓋 M18 新增的部分——Incident Engine、4 個情境、Practical DBA
Evaluation——不重複 M16/M17 已經寫過的 Docker 環境設定/reset/疑難排解，那些
對 Incident Simulator 完全適用（見下方「跟 Lab Framework 共用什麼」）。

## 1. 這是什麼、跟 Lab Framework 有什麼不同

Lab Framework（M16B）是**固定步驟**的引導式練習：每個 Lab 有一串預先排好的
step，使用者照順序做。Incident Simulator 是**投查式**的：使用者面對一個故障
情境，自己決定要先做哪個 observation（唯讀診斷）、要不要採取某個 action
（會改變系統狀態），順序不限、可以重複做同一個 observation，系統完整記錄下
使用者做了什麼、以什麼順序，結束時產生 Post-Incident Review。

兩者刻意共用同一套 Docker 執行層——**沒有蓋第二套架構**：

| | Lab Framework | Incident Simulator |
|---|---|---|
| 定義來源 | `labs/*.json` | `incidents/*.json` |
| 互動模式 | 固定一步一步 | 自由選 observation/action |
| 執行層 | `app/services/lab_engine.py` | 直接 import 並重用 `lab_engine._perform_action`/`_check_status`/`_check_config`/`_check_command` |
| Docker 控制 | `docker_lab.py` / `security_lab_docker.py` | 同一組模組，同一組 Docker 環境 |
| 進度資料表 | `lab_progress`（只存目前狀態） | `incident_attempts`（每次嘗試各自一筆，含完整時間軸） |
| 評分 | 無 | Practical DBA Evaluation（`app/services/incident_evaluation.py`） |

`app/services/incident_engine.py` 只新增兩件 Lab Framework 真的不需要的邏輯：
- `initial_state.setup` 的動態目標 sentinel（例如「系統自動挑一個 Secondary
  停掉」，Lab 的固定步驟不需要這種「自動選目標」）。
- action 的 `js` 裡 `{target_host}` 佔位字串代入——給「使用者自己選一個目標
  節點」的 action 用（例如 `rs.remove('{target_host}')`）。**這個代入只影響
  js 內容，不影響指令實際在哪個 container 裡執行**——`rs.remove()`/
  `rs.reconfig()` 一定是對 Primary 下，不是對著使用者選的（可能已經下線的）
  目標節點自己下，這是 M18 live Docker 驗證時修過的一個真實 bug（見下方）。

## 2. Incident 定義 Schema（`incidents/*.json`）

```json
{
  "incident_id": "replset-member-down",
  "title": "...", "domain": "Replication", "difficulty": "medium",
  "requires_docker": true, "docker_backend": "replica-set",
  "scenario": "...", "symptoms": ["..."],
  "initial_state": { "description": "...", "setup": ["stop_a_secondary"] },
  "objectives": ["..."],
  "observations": [{ "observation_id": "...", "label": "...", "action": {...} }],
  "available_actions": [{ "action_id": "...", "label": "...", "action": {...}, "risk": "safe"|"risky", "requires_target": true|false }],
  "success_conditions": { "type": "status_check"|"config_check"|"command_check", "check": "...", ... },
  "correct_action_ids": ["..."], "risky_action_ids": ["..."],
  "min_observations_before_action": 1,
  "hints": ["..."],
  "debrief": { "root_cause": "...", "correct_approach": ["1. ...", "2. ..."], "notes": { "<action_id>": "為什麼這個 action 不對/沒必要" } }
}
```

`observations`/`available_actions` 的 `action` 欄位形狀跟 Lab 的 `action` 完全
一樣（見 `practical-labs.md` 第 4 節），可以直接照抄 Lab 已經在用的 kind/js/
container 寫法。`correct_action_ids`/`risky_action_ids`/`debrief`/
`success_conditions` 這些「答案」不會回傳給前端（`incident_engine.public_incident()`
會過濾掉），避免使用者一進頁面就看到劇透。

## 3. Practical DBA Evaluation（M18C）

`app/services/incident_evaluation.py` 對一次嘗試的完整時間軸算出 6 項評估，
**每一項都附文字說明「為什麼通過/沒通過」，不是黑箱分數**：

1. **Diagnosis**——第一個 action 之前有沒有先做過至少一次 observation
2. **Evidence Gathering**——observation 數量有沒有達到 `min_observations_before_action`
3. **Correct Action**——有沒有做過 incident 標記為正解的 action
4. **Avoided Unnecessary Risk**——有沒有做過標記為 risky 的 action
5. **Verification**——最後一個 action 之後有沒有再 observe 一次確認結果
6. **Recovery**——`success_conditions` 最終有沒有真的達成

**明確不宣稱這是 MongoDB 官方的 DBA 能力評分**（`incident_evaluation.DISCLAIMER`
會原樣顯示在 Post-Incident Review 上），跟 Certification Readiness
（M15，`app/services/readiness.py`）的考試分數模型完全獨立、不共用任何計算
邏輯或資料表。

## 4. 跟 Lab Framework 共用什麼（不要重複查）

Docker 環境設定（replica-set lab 3 節點/port 27117-27119、security lab 獨立
`--auth` 環境/port 27217）、`docker_lab.py`/`security_lab_docker.py` 的
Docker-unavailable 優雅降級、三種 reset（Reset My Progress / Reset Docker
Environment / trainer.db 完全獨立）、疑難排解（Docker 沒開、port 衝突、
replica set 選不出 Primary）——全部照 [`docs/practical-labs.md`](practical-labs.md)
第 3、5、6、7 節，Incident Simulator 直接沿用，沒有另外一套。

## 5. Incident 專屬的 reset 順序建議

Incident 的 `initial_state.setup` 會**主動破壞環境**（停一個節點、加一個
delayed member 設定等）。如果上一次嘗試中途放棄、或環境已經被弄得比預期更糟
（例如示範 risky action 之後又重新 start 了一次 incident，疊加了兩次破壞），
建議順序是：

1. 該 incident 頁面點「Reset My Progress」（清掉這個 incident 的嘗試歷史）。
2. 該 incident 頁面點「Reset Docker Environment」（把底層 Docker 節點/帳號
   全部重建成乾淨狀態）。
3. 再點「Start Incident」重新開始。

只做 1 不做 2，新的嘗試的 `initial_state.setup` 可能疊加在一個已經被弄壞的
環境上（例如上一次嘗試已經停了一個節點沒重啟，這次又停了另一個，變成低於
majority）——這不是 Incident Engine 的 bug，是操作順序的問題，M18 live 驗證
時實際遇到過一次，屬於已知、可預期、有清楚修復方式的操作情境，不是程式錯誤。

## 6. 已知限制

跟 M16/M17 相同的限制類別——這個開發環境本身沒有 Docker daemon 常駐，M18 的
4 個 incident **已經在真的 Docker 上完整跑過一次端對端驗證**（見
`docs/milestones.md` 的 M18 條目），包含正解路徑與至少一個錯誤路徑，但長期
穩定性（例如反覆重跑數十次、極端 race condition）未經長時間壓力測試。
