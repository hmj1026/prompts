# MySQL — 連線 / 唯讀 MCP / sql_mode / listener strict-mode 風險

> zdpos-environment skill 子檔。觸發：MySQL 連線、schema introspection、`SELECT @@sql_mode`、寫 `XxxRecordWriterListener` / `queryBuilder()->insert(...)` 前的 strict-mode 風險評估、follow-up「production-switch」change 設計。

## MySQL 連線

| Env | Connection |
|-----|------------|
| local | `docker exec -i pos_mysql mysql -u root` (empty password); DB `zdpos_dev_2` |
| DEV/UAT/PROD | Cloud SQL Proxy (`/home/deploy/scripts/cloud-sql-proxy.sh`, started `@reboot`) |
| 地端 EIV2 (電子發票) | `192.168.2.246:3306` (MariaDB 10.1.38, 主機 `eiv2`；DB `eiv2`, `eiv2_archive`, `zdn_api`)。與 GCP 雲端虛擬機 (`vm1`/`vm2`) 網路完全隔離，不受線上 POS / LINE Pay 結帳依賴。 |

> 📝 事務異常狀態排查：
> - 線上問題調查唯讀權限配置：[Playbook：MCP 資料庫唯讀權限調製與線上問題排查 SOP](../../../../docs/operations/playbooks/mcp-database-investigation-grant.md)
> - 巨型事務被 KILL 後卡在 ROLLING BACK 診斷：[Playbook：巨型事務被 KILL 後 ROLLING BACK 排查與處置 SOP](../../../../docs/operations/playbooks/innodb-killed-rollback-troubleshooting.md)
> - 詳細診斷實例：[線上商戶 LINE Pay 串接與 EIV2 資料庫 ROLLING BACK 排查診斷分析](../../../../docs/analysis/2026-10-15-onongs-linepay-and-eiv2-rollback-investigation.md)

### Read-only MCP（schema introspection；2026-06-15 建，2026-09-14 補第四個）

四個唯讀 MCP（套件 `@benborla29/mcp-server-mysql`，`claude mcp add --scope local` → 只進個人 `~/.claude.json`，**不**進 repo——因 `.claude/` symlink 進 prompts repo，server-scope 會擴散到團隊/zdpos_dev）：
- `mysql-dev-ro` → local `pos_mysql` MySQL 5.7，帳號 `claude_ro`，`GRANT SELECT, SHOW VIEW` 給 6 個本地商家庫（含 `zdpos_dev_2`；**無** phpunit 的 `zdpos_dev`）。
- `mysql-dev-remote` → DEV `192.168.2.254` MariaDB 10.1.37（內網直連、不需 ssh tunnel），只 GRANT 11 個 dev/test/demo 庫。
- `mysql-uat-remote` → UAT `192.168.2.254:5058`（Cloud SQL Proxy，2026-07-17 建；**2026-08-04：host 由 `192.168.2.247` 改為 `192.168.2.254`——247 站點已消滅，舊座標回 `EHOSTUNREACH`（不是 proxy 沒起，別去嘗試重啟 proxy）；與 `:3306` 的 DEV MariaDB 是同主機不同 port 的兩套服務。個人 `~/.claude.json` 的 `MYSQL_HOST` 需同步改，改完須重啟 session 才掛載**；**與 PROD CPOS217 共用同一 Cloud SQL 實例**，`SHOW DATABASES` 可見 280+ 個真實商家正式營運庫），帳號 `claude_ro`，**只 GRANT `zdpos_demo218` 這一個庫**（注意：`SKILL.md` 的部署表寫的 `zdpos_218` 是 UAT **codebase / deploy 目錄名**〔`/var/www/zdpos_218/`〕，跟這裡的 **DB schema 名**`zdpos_demo218` 不是同一個字串，查詢下 schema 前綴時勿混用）。⚠️ 此帳號**禁止**再補 `*.*` 或任何其他商家庫的 GRANT——擴權限前務必先問過本檔這段風險說明。
- `mysql-vm2-remote` → **PROD ZCPOS217**（`vm2` 104.199.182.52，見 `SKILL.md` 環境表 #2）的 Cloud SQL Proxy 通道，走同一台 gateway `192.168.2.254:5060`（2026-09-14 建；`@@version` 回 MariaDB 10.1.38、hostname 含 `zdpos-397609.internal`，與 `references/mysql.md` 上方 sql_mode 表記載的 ZCPOS217 版本一致，確認非 DEV/UAT）。帳號 `claude_ro`，**只 GRANT `zdpos_popcorn`（同名字面商家）**，MCP 設定額外加 `MYSQL_DB=zdpos_popcorn` 雙重鎖定單庫。⚠️ 這是**唯一直接對 PROD 開的唯讀 MCP**——PROD 含真實營運資料，禁止再補其他商家庫 GRANT；`SKILL.md` §30「PROD 嚴禁 AI 自動登入」講的是 playwright 登入，不涵蓋這支唯讀 DB MCP，但風險等級應比照看待，只做 SELECT 排查用途。
- 📌 2026-11-04 實測現況（與上兩條的授權描述不同，擴權前先核對 `SHOW GRANTS`）：`mysql-uat-remote` 的 `information_schema` 可見 `zdpos_demo218`、`zdpos_onongs`、`zdpos_test001`、`zdpos_wanpo`、`zdpos_winelake` 五個庫；`mysql-vm2-remote` 為 T15 調查臨時加開 `zdpos_sanzhi`、`zdpos_feca`、`zdpos_cp` 的 `SELECT, SHOW VIEW`，調查結束應收回。兩個帳號 `max_user_connections = 4`，MCP 斷線（`ECONNRESET`）會留下閒置連線佔滿額度，需以管理帳號 `KILL`。
- ⚠️ DEV 主機**非乾淨 sandbox**（600+ 庫含真實商家 PII）→ **永遠不要 `*.*` grant、不要省略 `MYSQL_DB` 開全庫**；擴範圍只補對應 GRANT。UAT/PROD 共用實例風險更高，同一原則加倍適用。
- multi-DB 模式下 `DATABASE()` 為 null → 查詢**必帶 schema 前綴**（`zdpos_dev_2.<table>` / `zdpos_demo218.<table>`），否則報 no database selected。
- 工具須**重啟 session** 後才掛載（scope local 可跨重啟存活）。
- **不猜表名／欄位名**：本 session 尚未看過的表，先 `SHOW COLUMNS FROM <db>.<table>`（或 `DESCRIBE`）再寫查詢，且只選明列欄位（見下方「含帳密欄位的表」）。猜名造成 `Unknown column 'sales_total'`、`Table 'zdpos_dev.employee' doesn't exist` 等錯誤（35 個 session 共 97 次）。
- **`max_user_connections` 額度滿**：停止平行查詢，改一次一條；不要重試同一批。
- **`SELECT command denied`（`claude_ro`）**：回報「該表為存取缺口」，不要改猜另一張表重試。
- 📝 線上問題與 Bug 調查的唯讀權限調製 SOP，請見 [Playbook：MCP 資料庫唯讀權限調製與線上問題排查 SOP](../../../../docs/operations/playbooks/mcp-database-investigation-grant.md)。

### DEV 設定寫入（`system_config` 等測試前提；2026-11-19 實測）

唯讀 MCP 不能寫。要改 DEV 測試前提（例：QA 手冊 metadata `env-preconditions`）時，經 `ssh dev` 在遠端 shell 內取密碼，只放進 `MYSQL_PWD`，不輸出到對話：

```bash
ssh dev 'cd /var/www/www.zdpos.tw/zdpos_develop \
  && export MYSQL_PWD="$(grep -E "^\\\$db_pass" protected/config/dev.php | tail -1 | sed -E "s/.*\"([^\"]*)\".*/\1/")" \
  && mysql -h 192.168.2.254 -u root zdpos_dev -e "
     SELECT config_value, uby, udate FROM system_config WHERE config_name=\"<name>\";
     UPDATE system_config SET config_value=\"<new>\", udate=NOW(), uby=\"<帳號>\"
       WHERE config_name=\"<name>\" AND config_value=\"<old>\";
     SELECT ROW_COUNT() AS affected;"'
```

- `dev.php` 有被註解掉的舊 `$db_pass`：以 `^\$db_pass` 錨定行首、取最後一筆（`tail -1`），勿用固定行號。
- UPDATE 帶 `AND config_value=<old>`：他人已改過時 `affected=0`，先回報、不覆蓋。
- 寫入前記下舊值、`uby`、`udate`，寫進手冊修訂紀錄或回報；`uby` 不是自己時先告知使用者。
- `SystemConfig::getValue()` 無快取，下一個請求即生效。

### 含帳密欄位的表

查這些表時明列欄位。`SELECT *`（含 `t.*`）會被 PreToolUse hook `.claude/hooks/pre-mysql-sensitive-select.sh` 擋下；新增表時同步改該 hook 的 `SENSITIVE_TABLES`。

| 表 | 帳密欄位 | 常用的安全欄位 |
|---|---|---|
| `data_redeemtype` | `api_var1`～`api_var5`（第三方兌換 API 金鑰）、`api_url` | `redeem_type`, `redeem_name`, `redeem_action`, `api_env`, `state` |
| `data_station` | `dvr_user`, `dvr_pass` | `store_no`, `station_no`, `station_id`, `need_table`, `need_employee` |

## MySQL sql_mode（event-dispatcher listener prerequisites）

### Local Docker (2026-05-28 verified)

```
session_mode: ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION
 global_mode: ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION
```

✅ 四個 strict flag 皆不存在：`STRICT_TRANS_TABLES` / `STRICT_ALL_TABLES` / `NO_ZERO_DATE` / `NO_ZERO_IN_DATE`。

驗證指令：

```bash
docker exec -i pos_mysql mysql -u root -D zdpos_dev_2 -e \
  "SELECT @@SESSION.sql_mode AS session_mode, @@GLOBAL.sql_mode AS global_mode\G"
```

### PROD / UAT（2026-05-28 verified by user via SSH）

| Env | 版本（2026-08-04 驗證） | sql_mode | 與 local 差異 |
|---|---|---|---|
| PROD CPOS (CPOS217) + UAT (DB schema `zdpos_demo218`) | **MySQL 8.0.31-google** | `ALLOW_INVALID_DATES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION` | 多 `ALLOW_INVALID_DATES`（明確允許 `0000-00-00` / `2026-02-30` 之類無效日期；比 local 更寬鬆，永不可能命中 NO_ZERO_DATE 行為）。**UAT 與 PROD CPOS 共用同一 Cloud SQL 實例 / DB，sql_mode 必然相同；不需另跑 UAT 驗證。** |
| PROD POS (ZCPOS217) | **MariaDB 10.1.38** | `NO_AUTO_CREATE_USER,NO_ENGINE_SUBSTITUTION` | 少 `ERROR_FOR_DIVISION_BY_ZERO`（除零回 NULL 不發 warning）；多 `NO_AUTO_CREATE_USER`（GRANT-only，與 listener 寫入無關） |

> ### ⚠️ PROD 是異質的 — 跨 PROD 的 SQL 以 MariaDB 10.1 為最低共同分母
>
> 兩個 PROD 跑同一份碼基、同一份部署 SOP，但引擎不同代：
>
> | 能力 | CPOS217 / UAT (MySQL 8.0.31) | ZCPOS217 (MariaDB 10.1.38) |
> |---|---|---|
> | `JSON_TABLE`（MySQL 8.0.4+ / MariaDB 10.6+） | ✓ | **✗** |
> | `JSON_EXTRACT` 等 JSON 函式族（MariaDB 10.2+） | ✓ | **✗** |
> | 原生 `JSON` 型別（MariaDB 10.2 起才是 LONGTEXT 別名） | ✓ | **✗** |
>
> 推論：
> 1. **新表要存 JSON 一律用 `TEXT`/`LONGTEXT` 欄存 `json_encode` 字串**，不要用原生 `JSON` 型別。
>    既有先例＝拆帳 `split_bill_session.summary`(LONGTEXT) / `sales_relation.payload`(TEXT)，
>    選型理由已寫在 migration `m260723_100010_..._SplitBillSession.php:12-13`。
> 2. **需要解析 JSON 欄的批次稽核，唯一可攜形式＝應用層迭代**（撈回 → `json_decode` → PHP 端比對）。
>    既有樣板：`protected/commands/PointConsistencyCheckCommand.php`
>    （`actionReport` 唯讀 / `actionFix` 分離 / `prepareEnvironment($config,...)` 逐商家 config /
>    `currentDatabase()` 接縫）。
> 3. 寫 SOP 時若真要給 `JSON_TABLE` 快捷版，**必須標明「僅 CPOS217/UAT 可用」並保留應用層版本為主路徑**，
>    否則 ZCPOS217 部署當下無 SOP 可用。
>
> local 5.7.44 / DEV MariaDB 10.1.37 同樣皆無 `JSON_TABLE`，故 5 個環境中只有 2 個支援。

✅ 兩個 PROD 環境（含 UAT 共用 CPOS DB）皆無 `STRICT_TRANS_TABLES` / `STRICT_ALL_TABLES` / `NO_ZERO_DATE` / `NO_ZERO_IN_DATE`，event-dispatcher listener 切到 production-switch 不會被 strict mode 擋；下方 MEDIUM (varchar 截斷) 與 LOW (datetime 空字串) 風險今日仍為 silent，需待 DBA 主動啟用 STRICT 才會浮現。

### DEV

DEV 最近一次記錄同 local（見 memory `trap_db_silent_truncation_test_fixture.md`：`ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION`）。任何 follow-up 「production-switch」change（如把 `PosController` inline INSERT 切到 event dispatcher）MUST 先在 PROD-equivalent DB 重跑 `SELECT @@sql_mode` 再決定 listener 是否需要補欄寬 migration / NULL 護欄。

### Listener-write strict-mode risk 速查（surviving SSOT；原 `add-event-dispatcher-infrastructure` §10.5.2）

| 表 | Engine | NOT NULL 覆蓋 | varchar 截斷高風險欄 | datetime 空字串風險 |
|---|---|---|---|---|
| `log_voucher_operating` | MyISAM | ✅ 全覆蓋（含 DEFAULT 兜底） | `uby` (10) / `store_no` (10) / `sales_no` (10) | — (listener 自填 `date('Y-m-d H:i:s')`) |
| `record_dib` | MyISAM | ✅ 全覆蓋（含 DEFAULT 兜底） | `item_name` (40) | `cdate` 走 `(string)$event->cdate`，依賴 caller |
| `record_free` | MyISAM | ✅ 全覆蓋 | `customer_name` (20) / `item_name` (40) / `remark` (30) / `store_no` (10) | `cdate` nullable 但 `(string)null === ''` 在 STRICT+NO_ZERO_DATE 失敗 |

> 完整 per-column audit（LOW/MEDIUM 細節）原在 `add-event-dispatcher-infrastructure` change 的 `tasks.md` §10.5 closing note，該 change 已 squash-merge 進 develop、未獨立 archive（merged spec `openspec/specs/event-dispatcher/spec.md` 不含此審計）。現存 SSOT = 上方 strict-mode risk 速查表 + memory `trap_db_silent_truncation_test_fixture.md`。

### Forward-looking checklist（新增 listener 必跑）

1. `SELECT @@sql_mode` 重跑（local 至少；若是 production-switch 必含 PROD）。
2. `SHOW CREATE TABLE <target>` — 注意 `DESCRIBE` 對 `DEFAULT ''` 與 no-default 顯示一致，**MUST** 用 SHOW CREATE TABLE 才能區分。
3. 對照 listener INSERT key 列表：每個 NOT NULL 無 DEFAULT 的欄位 MUST 有 listener-supplied value。
4. datetime 欄不可塞 `(string)null` / `''`；caller 端確保傳有效 `Y-m-d H:i:s` 或 listener 用 `?: null`（前提：欄位 nullable）。
5. varchar 寬度偏緊欄（≤40）對中文輸入有截斷風險：寫 integration test 用接近上限的 fixture 探邊界（參考 memory `trap_db_silent_truncation_test_fixture.md`）。
6. MyISAM 表無 transaction → listener fire-and-forget 模式正確；但測試 cleanup MUST 手動 DELETE，不能依賴 `IntegrationTestCase` auto-rollback。
