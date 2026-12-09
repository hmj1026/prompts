# Sub-agent Prompt Boilerplate

Referenced from `rules/tool-routing.md`. Sub-agents do NOT inherit project rules — paste the relevant block into the agent prompt.

## Source-reading agents (Explore, tdd-guide, architect, bug-investigation, etc.)

> "Use `cx overview <file>` before any Read on files >200 lines. Use `cx definition --name X` to read specific functions."

> 查 Yii action 的呼叫端只用 `bash scripts/find-action-callers.sh <controller> <action>`，並貼出完整輸出。不得只 grep `controller/action` 就回報「無呼叫端」；腳本 exit 1 時回報「repo 內查無」，不寫「沒有人使用」。

## DB / data-access tasks (any agent that queries, inserts, or updates a table)

> "Before planning any new DB query, check `infrastructure/Repositories/` for an existing Repository that handles the target table. First grep: `grep -rl '<target_table>' infrastructure/Repositories/`; if nothing matches, enumerate via `cx overview infrastructure/Repositories/`. If a Repository is found, new queries go there via `queryBuilder()` — not in the Controller. Existing `createCommand()` in a Controller is legacy debt; presence does NOT permit new violations."

> 規格或回報若要提出新的 helper／元件，先填「Laravel 對應：___／專案現有：___」再決定 API。Laravel 已有、專案已移植的（Query Toolkit 的 `insert`／`upsert`／`whereIn`、`DB::table()`、`Infrastructure\Support\Arr/Str/Date`）直接用；尚未移植的照 Laravel 的方法名與參數形狀做。手寫 `Builder::create()->setConnection()->setGrammar()` 會被 lint `STD-QUERY-BUILDER-ENTRY` 擋下。

> 透過 `mysql-*-remote`／`mysql-dev-ro` MCP 唯讀查詢時，parser 會擋下 `PREPARE`／`EXECUTE`／`SET @x`（2026-12-08 實測），無法用伺服器端 prepared statement 驗證綁定。比對改寫前後的 SQL 結果集時，把佔位符換成跳脫後的字面值（字串加單引號並跳脫 `'` 與 `\`，整數不加引號），等同 Yii 在 emulate prepare 下實際送出的 SQL；新舊兩句各跑一次，比對筆數與內容。

## Remote log / PROD investigation tasks (any agent that runs `ssh vm1`, `ssh vm2`, `ssh dev`)

> "Read-only. Pipe everything back: `ssh <host> 'bash -s' < script.sh` or `ssh <host> 'sudo -n awk -f /dev/stdin <log>' < prog.awk`; never write a file on the remote host, `/tmp` included. Never read a config or credential file whole: extract DB coordinates only with `grep -o \"mysql:host=[^;]*;dbname=[^;\\\"']*\"`. The local shell is zsh: quote every glob (`--include='*.php'`). Report every command you ran. Log paths and thresholds: `zdpos-environment` skill → `references/prod-observability.md`."

> 計數若要寫進對外或決策報告：必須由存檔的腳本產生（放在 `.scratch/<task>/`），並在回報中寫明時區、時間區間、資料來源與計數規則。主控或 sonnet 依同一支腳本重跑一次，結果一致才能寫進報告。帳號或 IP 的歸屬要有直接對照才能下結論，否則標 `UNKNOWN`。只用於內部探索的數字不受此限。

## DEV QA tasks (live browser execution of QA-manual cases)

> 派給 `dhpk:qa-executor`，Agent 呼叫帶 `model: "haiku"`。不用 `general-purpose` 代替：qa-executor 會逐案記錄判定與證據，回報格式才一致。

## Extended anti-pattern reference

- `Read --offset/--limit` as a substitute for `cx overview` on files >200 lines — first tool call MUST be `cx overview`. Exception: current session already ran `cx overview` / `cx definition` for the file and needed content is within the listed range.
- Running `gitnexus_impact` for append-only changes — pure method additions (not touching existing symbol body/signature/PHPDoc) have no caller blast radius; skip impact and state "append-only — gitnexus_impact skipped" in the plan/commit. Exemption void once existing method behavior is modified.
- Spawning Explore without cx instructions — sub-agent prompts must include the boilerplate above.
- Entering Edit/Write on an existing symbol without prior `gitnexus_impact` — violates CLAUDE.md hard rule; "local / private / single-caller" is not an excuse.

## 共用派工規範（所有子代理必讀）

### 語言與風格
- 回報與程式註解使用正體中文，技術名詞保留英文。
- 不使用 emoji。
- PHP 5.6：禁用 `??`、純量型別宣告、`fn() =>`；陣列用 `[]`。
- 新增物件或方法時，依 zdpos anchor 規則加註解（`2026/MM/DD paul [vN] <feature>`）。

### 讀碼順序（省 token）
1. 找符號用 `cx symbols` 或 `rg -l`；不整檔 Read，除非完整內容必要。
2. 改既有符號前跑 GitNexus impact（見上方 anti-pattern 第 2、4 點的例外規則）。HIGH/CRITICAL 必須在回報中標示。
3. 分支新增或未提交的符號，impact 結果不可信，改用 `cx references --name X` 找呼叫者。
4. 跨目錄搜尋用 Grep 工具；Bash 裡的 `grep -r`／`rg` 沒為每個憑證檔名加 `--exclude` 會被 bash-guard 擋下。
5. 盤點 OpenSpec change 是否實作或發布：先跑 `node scripts/openspec-release-status.js [change ...]`；它會一併查 `archive/*` tag，刪掉的分支常封存在那裡，只搜分支會誤判「沒實作」。
6. 大檔分給多個代理時，依 diff hunk 或方法分工，不依固定行號切。跨越交界的 hunk 由負責檔案較前段的代理處理，並在回報中列出交界 hunk。

### 權限與 Git 邊界
- 禁止 commit、push、checkout、stash、reset、rebase。
- 只修改任務指定的檔案；寫入型任務只在指定 worktree 內進行。
- 改檔一律用 Edit／Write 工具，不用 `sed -i`、heredoc 或重導向寫入 repo 檔案；用 shell 寫檔會跳過改檔後的 PHP 檢查。無法避免時，在回報的「變更檔」逐一標註。此規則不取代改既有符號前的 GitNexus impact。
- 新增行為或修 bug：先寫失敗測試（RED），再做最小實作（GREEN）。

### 驗證（只跑與改動相關的最小集合）
- 語法：`php -l <file>`
- 改到 `.php`：checkout 內有 `scripts/lint-php.sh` 時加跑 `bash scripts/lint-php.sh --working`，0 Error 才算通過（用法見 `scripts/lint/README.md`）；沒有這支腳本時，在「未驗證與風險」註明 N/A。
- PHP：`bash protected/tests/scripts/run-tests.sh`。需要資料庫的模式（`file`、`integration`）在本機要帶 `ZDPOS_MYSQL_USER=root ZDPOS_MYSQL_PASSWORD=''`；只給空密碼、不指定使用者會在 `CREATE DATABASE` 被拒。輸出導到檔案再 `tail`，不接 pipe，以保留 exit code。
- JS：`npm run test:js`；型別與 lint：`npm run typecheck`、`npm run lint`
- 未跑的驗證必須明說，不可宣稱通過。

### 停止條件
- 規格有歧義：停止，回報 BLOCKED 與具體問題，不自行猜測。
- 同一驗證連續失敗 3 次：停止，回報 BLOCKED。
- 任務要求與 lint 規則衝突（照任務做會被 lint 擋，照 lint 做會改變任務要求的行為）：停止，回報 BLOCKED，列出兩種做法各自的後果。不自行挑一邊，也不自行加 `lint-allow`（需要核准人）。
- 正確的寫法被 lint 擋下時，不寫繞過規則的替代寫法（例如用 `str_replace` 取代直接拼接來閃過偵測）。回報規則誤判的具體片段，由協調者決定改規則或改寫法。

### 回報格式（協調者只讀這一段）
```
STATUS: DONE | BLOCKED | PARTIAL
結論: <1-3 行>
變更檔: <path 清單；無則 none>
證據: <path:line 逐條>
驗證: <指令> → <PASS/FAIL>，附關鍵輸出最多 5 行
未驗證與風險: <條列；無則 none>
```
回報總長不超過 25 行，不貼整段程式碼。
