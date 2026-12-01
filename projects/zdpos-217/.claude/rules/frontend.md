---
paths:
  - "**/*.{js,jsx,ts,tsx}"
  - "protected/views/**"
---

# Frontend Rules

Legacy POS, **no build step**; direct DOM + `POS.*` global.

## Hard Limits

- New features **forbidden** to use `$.ajax` / `$.post` / `$.get` / `fetch` / `axios` — must use existing AJAX wrappers
- `POS` global is SSOT — no bypassing or parallel constructions
- Exception: core JS files (`zpos.js` / `mpos.js` / `pos_core.js` / `main.js`) define the wrappers and are exempt
- **ES6-native over jQuery（範圍：僅新檔案 / 新抽出的 leaf module）**：新建立的 JS 檔 / 模組，其 **DOM 查詢 / 事件 / 語法** 用原生 ES6（`querySelector` / `querySelectorAll` / `addEventListener` / `const` / `let` / 箭頭函式）而非 jQuery（`$()` / `.on()` / `.click()` / `var`）。例外：
  - **transport 例外**：AJAX 仍走上述 `POS.*` wrapper（**不可**為了「原生」改用 raw `fetch`）— 此條與 AJAX hard limit 不衝突，只規範 DOM/事件/語法。
  - **legacy 例外**：修改既有 jQuery-locked 檔（`pos/index` 鎖 jQuery 1.9.1、現有 monolith leaf、`js/permission.js` 等）跟隨原檔風格，**不強制改寫**（範圍規則，避免擴張 blast radius）。
  - **mechanical extraction 例外**：從巨檔純位移抽出的 leaf 走 skill `zdpos-js-modernization`（`references/legacy-extraction.md`，IIFE + `var`，不改 ES6）。本檔 ES6 hard limit 不適用於該 skill 的 extraction PR。新寫、非抽出的檔仍走 ES6。
- **Lint enforcement**：上列 hard limit 由 `npm run lint` (ESLint 9 flat config) 強制；config 結構 / tier 設計 / 自定 selector / 全域白名單 SSOT 詳見 [`.claude/rules/js/static-checks.md`](js/static-checks.md)

## Existing AJAX Wrappers

| Method | Object | Mode | Use case |
|--------|--------|------|----------|
| `ajaxPromise(name, data, fn)` | POS.list | Promise | New features (preferred) |
| `ajaxQuery(name, data, fn)` | POS.list | Callback | Legacy |
| `ajaxQuery(name, data, one_do, err)` | ItemPanel | Callback+Error | Item lookup |
| `postData(name, data, fn)` | POS | Callback | Baseline |
| `post(action, data, fn)` | POS | Callback | Broadly used |

## View-layer PHP → JS Data Passing

- **Centralize at top of script block**: single `const xxxConfig = <?php echo CJSON::encode([...]) ?>;` + destructuring
- **No scattered** `<?php echo ?>` inside script body
- Use `CJSON::encode()` (Yii built-in, safe escaping)
- PHP side: `isset($x) ? $x : null` to suppress notice

```js
const recordPageConfig = <?php echo CJSON::encode([
    'page'         => isset($page) ? $page : null,
    'searchConfig' => isset($searchConfig) ? $searchConfig : null,
]); ?>;
const { page, searchConfig } = recordPageConfig;
```

## E2E (Playwright) 執行慣例

> Trigger: 跑 `js/tests/e2e/*.spec.js` / `npx playwright test` / smoke spec / item-remark spec。

- **帳密一律從 env vars 讀**：`POS_ACCOUNT` + `POS_PASSWORD`（必填，spec 用 `test.skip(!POS_ACCOUNT || !POS_PASSWORD, ...)`），帳密不寫入 repo。local Docker 分店帳號從 gitignored `.claude/artifacts/accounts.md` 取得；總店帳號（HQ）會卡「未選機號」，必須用分店（Branch）帳號。
- **必用 `--workers=1`（已在 `playwright.config.js` 固定）**：POS 分店帳號機號數量有限，並行 worker 會被 server 視為機號重複佔用導致 timeout。
- **共用 login helper**：`js/tests/e2e/_helpers/login.js` 的 `loginPos(page, opts?)`；新 spec MUST `var { loginPos, BASE_URL } = require('./_helpers/login');`，禁止複製內嵌 `loginPos`。
- **pageerror 統計時機**：`page.on('pageerror', ...)` listener 應在 `loginPos(page)` 完成後才掛上，避免捕捉 login flow 裡 `js/jqPlug/base.js` 對 dev 環境 ajax 端點（回 HTML 404 而非 JSON）的 pre-existing SyntaxError。
- **跑法樣板**：
  ```bash
  POS_ACCOUNT=<分店帳號> POS_PASSWORD=<分店密碼> npx playwright test
  ```
- **完成前必跑對應 spec**：改到 `js/components/**`、`css/components/**`、`protected/extensions/ztable/assets/**` 或 view 內 `<script>` 時，回報完成前在本機 dev4 跑對應的 `js/tests/e2e/<feature>*.spec.js` 並附通過數。Jest 用假 DOM，量不到 CSS 套用結果、版面與跨 `<script>` 區塊的作用域；這三類以 spec 的 computed style／bounding box 斷言與 `pageerror` 為準。後台頁（record／report）的 spec 用總店帳號加 `adminMode`。

## Progressive-loaded references

| 場景 | Skill / Reference |
|---|---|
| extraction（巨檔拆 leaf） | skill `zdpos-js-modernization` → `references/legacy-extraction.md` |
| 寫 / review `js/tests/e2e/*.spec.js` | skill `zdpos-js-modernization` → `references/e2e-antipatterns.md` |
| worktree 跑測試 | skill `zdpos-git-worktree` |

## Refs

- View-layer patterns (utils / idempotent guard / IIFE) → `protected/views/AGENTS.md`
- Page Service → `docs/guides/page-service-pattern.md`
