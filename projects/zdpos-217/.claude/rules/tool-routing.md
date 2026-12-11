# Tool Routing

> **Canonical**: `${CLAUDE_PLUGIN_ROOT}/rules/tool-routing.md` (dhpk v0.4.0+) — read that for the cx / gitnexus / claude-mem / Read / Grep decision tree, tie-breakers, and `gitnexus_impact` timing rules.

## zdpos additions

- **claude-mem**: zdpos runs claude-mem MCP. The session-start hook auto-matches context; for explicit lookups: `claude-mem smart_search "<module or symbol>"` before spawning Explore agents.
- **gitnexus index name**: `zdpos-217`. Resources reachable at `gitnexus://repo/zdpos-217/{context,clusters,processes,process/<name>}`. If a tool warns the index is stale → `node .gitnexus/run.cjs analyze`（設定由 repo 根 `.gitnexusrc` 提供：`maxFileSize` 2048 KB、`indexOnly`；勿用 `npx`，會繞過 `~/.local/bin/gitnexus` 的 OOM shim）。改 `.gitnexusrc`／`.gitnexusignore` 後第一次重建加 `--force --no-parse-cache`。（2026-06-26 修正：舊名 `zdpos_dev` 索引已 remove，以 root `CLAUDE.md` GitNexus 區塊為準。2026-11-12：預設 512 KB 曾使 PosController／ReportController／StockController／Device.php／zpos.js／zpos/list.js 整檔未入索引。）
- **Yii action 的呼叫端一律用 `bash scripts/find-action-callers.sh <controller> <action>`**：只 grep 路由字串 `controller/action` 會漏掉 view 內的相對網址（`url = "search"`），曾兩次誤判 `VoucherController::actionSearch` 無呼叫端。exit 1 只代表 repo 內查無；DB 選單、外部系統、排程要查正式機 access log。
- **zdpos 圖譜不涵蓋清單（直接走 `git grep`，不必先跑 impact）**：Yii `actionXxx` 的上游（用上一條的腳本）、`$this->app()->svc->m()`（Service 與 Repository 同名時兩者都查）、`POS.*`／`self.x = function` 的 legacy JS 方法、POS ajax 名稱字串（`ajaxPromise('xxx')` ↔ `PosController::doAjax` 的 `case "xxx":`）。範例：`git grep -n -E "(->|::)X\(" -- protected domain infrastructure ':!protected/tests/coverage'`；`git grep -n -E "['\"]customerPoint['\"]" -- js protected/controllers protected/models protected/extensions/zpos protected/views ':!protected/tests/coverage'`。`js/zpos.js` 與 `js/zpos/*.js` 為重複實作，兩邊都要看。
- **zdpos `git grep` 固定排除**：`':!protected/tests/coverage'`（coverage HTML 有進版控，會灌爆結果）、`':!*.min.js'`。
- **查規格依據用 `rg`**：`openspec/changes/**` 與 `docs/qa/**` 未進版控，`git grep` 搜不到。判斷「某行為是否為規格要求」時以 `rg -n` 搜 `openspec/changes/<change>/` 與 `openspec/specs/`，兩處都沒有才算無依據。
- **detect_changes 用 CLI**：`node .gitnexus/run.cjs detect-changes --scope compare --base-ref master --repo .`；MCP 版在本 repo 輸出常超過上限。
- **gitnexus impact / detect_changes 對「分支新增 / 未提交」符號不可信**：index 以已提交碼基為基準。branch 新增的類別 / 方法（如未 merge feature branch 的 `MenuAccessPolicy::decide`）→ `gitnexus_impact` 回 "not found"；未提交 hunk 的行號偏移會讓 `detect_changes` 誤映到鄰近舊符號（曾把 `Controller::checkPermission` 改動誤報為 `getStation` / purchase flow、給假 risk 評級）。對 branch-new / uncommitted 符號改用 `cx references --name X` 求 caller，勿信 impact / detect_changes 的 blast radius 與 risk。
- **Grep 工具可能不存在**：改用 Bash `git -C <repo> grep -n PATTERN -- <dir>`（遞迴搜尋把目錄放在 `--` 後）。
- **Read 先於 Edit**：Edit 前必先 Read 該檔；遇「modified since read」須重新 Read 再 Edit。
- **不在前景 `sleep N && poll`**：等待用 `run_in_background` 或 Monitor。
- **`git add` 只給明確檔案路徑**：禁用 `-A`、`.`、目錄。
- **bash-guard 指令寫法**：git 放在指令第一個字並用 `git -C <字面路徑>`，前面不接 `cd ... &&`；目標用字面檔案路徑，不用萬用字元或 `$VAR`。
- **bash-guard 與多行腳本**：含引號的多行 Python／PHP 腳本先用 Write 寫到 scratchpad 再執行，不放進 heredoc（guard 會把 heredoc 內容當 shell 文字解析而擋下）。
- **以命中清單做安全類盤點不是窮舉**：用 lint 或 grep 命中建立注入、越權這類盤點時，另派一個不看命中清單的獨立列舉（例如逐一列舉未登入可達 action，再看本體有無請求值進 SQL），兩邊取聯集；修一個 sink 後，同檔再以 sink 的形狀搜一次同型寫法。回報時寫明清單來源與該規則已知不偵測的樣態（`STD-SQL-INTERP` 的清單在 `scripts/lint/README.md`）。2026-12-08 曾因 `IN (" . $var . ")` 未被規則命中，漏掉一個未登入注入點。
- **判定 action 是否有登入閘要追到基底類別**：`ZadminController::actionInit()`（ReportController 等開頭呼叫的 `parent::actionInit()`）兩個分支都會中止未登入請求；只看 action 本體會把這類 action 誤判為未登入可達。
- **orca 派 Codex**：spec 第一段要求 worker 把任務全文與進度寫進 scratchpad 的 checkpoint 檔，每完成一段更新。收到 `Worker stopped without reporting` 時先看產出物（`git diff --stat`、輸出檔與測試 log 的時間戳）並自己重跑驗證指令驗收；確定沒做完才用 `orchestration send` 重送 spec。需要讀大檔（PosController、全 controller 列舉）的任務改派 Claude subagent。派工前先看 Codex 額度（worker 終端狀態列的 `5h`／`weekly` 剩餘）：weekly 低於 10% 時改派 Claude subagent；2026-12-09 曾在 weekly 剩 2% 時派出長任務，worker 寫完程式後停在用量上限，未送 `worker_done`。
- **Sub-agent prompt template**: zdpos has a local copy at `.claude/docs/subagent-prompt-template.md` with project-specific source-reading boilerplate (DDD layer paths, Yii framework path, MySQL container) — paste the relevant block into every Explore / specialist agent prompt.

## Cross-references

- `${CLAUDE_PLUGIN_ROOT}/rules/tool-routing.md` — canonical decision tree
- `dhpk:tool-routing` skill — longer prose version with examples
- `.claude/docs/subagent-prompt-template.md` — zdpos sub-agent prompt boilerplate
