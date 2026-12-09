---
name: zdpos-vendor-spec-markdown
description: 宜睿／Edenred 等供應商 PDF、CSV 轉成 zdpos 整合用結構化 Markdown（Part 3 API 表格、Checksum、§4.1 Response Code、對帳檔 15 欄、驗證報告）。Use when 使用者提到 markitdown、PDF 轉 MD、eVoucher 規格書、每日對帳檔規格、Kick off 整合說明、附件 20261208、SOAP 附錄、RESPONSE_CODES、或要求重跑 MD 與 PDF 驗證——即使未說「技能」也應優先讀本 skill。Not for 協作者手冊／QA 手冊編譯（用 zdpos-doc-studio）、應用程式碼修改、OpenSpec 歸檔。
---

# zdpos 供應商規格 Markdown 轉換（`zdpos-vendor-spec-markdown`）

把 **PDF／CSV 權威來源** 轉成工程可維護的 **Markdown SSOT**，並用腳本做 **PDF 字面＋規則** 驗證。本 skill 實體位於 `prompts/projects/zdpos-217/.agents/skills/zdpos-vendor-spec-markdown/`；`zdpos-217` 工作樹以 symlink 指向此目錄。範例批次：`zdpos-217/.claude/attachments/20261208_2/`。

## 何時讀參考

| 情境 | 讀取 |
| --- | --- |
| 判斷檔案類型、目錄約定 | [`references/document-types.md`](references/document-types.md) |
| 編排 eVoucher §3 API 章節 | [`references/part3-api-style.md`](references/part3-api-style.md) |

## 依賴工具

- `markitdown` — PDF → `.md.raw`
- `pdftotext`（poppler）— MD vs PDF 字面比對
- `pdftohtml -xml` — 每日對帳規格 **紅字必填**（`#ff0000`）還原（需時才用）
- Python 3 — 同目錄下腳本

## 工作目錄

指定一個批次資料夾為 `--root`（內含 PDF、產出的 `.md`、可選 CSV）。所有腳本透過環境變數 `ZDPOS_VENDOR_DOC_WORKDIR` 解析路徑。

**CLI 入口（建議）：**

```bash
SKILL=.agents/skills/zdpos-vendor-spec-markdown/scripts
ROOT=zdpos-217/.claude/attachments/20261208_2   # 範例

python3 "$SKILL/vendor_doc.py" --root "$ROOT" extract          # 全部 *.pdf → .md.raw
python3 "$SKILL/vendor_doc.py" --root "$ROOT" cleanup-evoucher
python3 "$SKILL/vendor_doc.py" --root "$ROOT" format-api-tables
python3 "$SKILL/vendor_doc.py" --root "$ROOT" restructure-evoucher
python3 "$SKILL/vendor_doc.py" --root "$ROOT" verify-all        # 總驗證 + MD_vs_PDF
```

## 標準流程

### 1. 擷取（extract）

- 對每個 PDF 執行 `markitdown`，輸出 **`*.md.raw`**（保留機械擷取，不當最終文件）。
- 跳過 `Zone.Identifier` 等非文件。

**完成條件：** 每份目標 PDF 都有對應 `.raw`，且主要章節標題可在 raw 內搜到。

### 2. 依文件類型加工

#### A. eVoucher API 規格

順序固定（重跑 `restructure-evoucher` 時 **會保留既有 §3**，僅替換封面、§1–2、§4）：

1. **`cleanup-evoucher`** — 去頁碼／TOC 噪聲、補 `##` 標題（可選，若已 hand-tuned §3 可跳過）。
2. **手動或腳本** — §3.2／3.3 Request／Response 表（若 `format-api-tables` 未涵蓋）。
3. **`format-api-tables`** — §3.1、3.4–3.7 API 表格式。
4. **`restructure-evoucher`** — Part 3 風格寫 §1–2、§4.1（`RESPONSE_CODES` 常數）、導覽；§2.1.1／2.1.2 可含 **完整 SOAP XML 附錄**。
5. 編輯 `restructure_evoucher_doc.py` 內 `RESPONSE_CODES` 僅在 PDF 附錄變更時。

#### B. 每日對帳規格

- 手動編 MD：SFTP、mermaid、**15 欄**表、紅字 **必填** 欄（11 個）。
- `BusinessDay`：欄必填，值可空。

#### C. 對帳範例 CSV

- 以 **CP950** 讀原檔驗證；產 **UTF-8-BOM** 版供規格合規。
- 撰寫 `*_result.md` 摘要（必填規則、編碼警告）。

#### D. Kick off 簡報 PDF

- markitdown 後 **手排**：Agenda、API 清單、**Mermaid** 補流程圖；不期待與 PDF 像素級一致。

### 3. 驗證（verify）

```bash
python3 "$SKILL/vendor_doc.py" --root "$ROOT" verify-all
```

產物：

- `ALL_verification_report.md` — 結構、CSV、§4.1、§3.x 章節、SOAP 範例值
- `MD_vs_PDF_verification.md` — `pdftotext` 細項

**完成條件：** `FAIL` 為 0；`WARN` 僅允許已知項（例：原範例 CSV 為 CP950、Kick off 流程圖 SKIP）。

## 腳本索引

| 腳本 | 用途 |
| --- | --- |
| [`scripts/vendor_doc.py`](scripts/vendor_doc.py) | `--root` + 子命令 |
| [`scripts/markitdown_cleanup_evoucher.py`](scripts/markitdown_cleanup_evoucher.py) | eVoucher raw 清理 |
| [`scripts/format_evoucher_api_tables.py`](scripts/format_evoucher_api_tables.py) | §3.1、3.4–3.7 表 |
| [`scripts/restructure_evoucher_doc.py`](scripts/restructure_evoucher_doc.py) | 全篇 Part 3 風格 §1–2、§4 |
| [`scripts/verify_all.py`](scripts/verify_all.py) | 批次總驗證 |
| [`scripts/verify_md_vs_pdf.py`](scripts/verify_md_vs_pdf.py) | PDF 字面比對 |

附件目錄下的 `_*.py` 為開發期副本；**以本 skill `scripts/` 為準**，用 `--root` 指向實際批次。

## 常見陷阱

- **§4.1 雙欄**：勿信任 markitdown 自動中英配對；維護 `RESPONSE_CODES` 並跑 `verify-all`。
- **Checksum 空欄**：`ShopCode==TerminalSSN`、Redeem 的 `TranAmount==TranTerminalDateTime`（空 `TranCodeRef`）。
- **`restructure-evoucher` 會改 §1–2／§4**：§3 從現有 MD 抽出貼回；改 §3 後可再跑 restructure。
- **Regex 表**：內文用 `` `^\d{3}$` ``，勿留下 `\\d` 雙跳脫（除非刻意對應舊 raw）。

## 與其他 skill 邊界

- **`zdpos-doc-studio`** — `docs/collaborators`／`docs/qa` 編譯與 HTML，不處理供應商 PDF。
- **`zdpos-php-patterns`** — 實作 Checksum／IN 查詢時參考，不負責轉檔。

## 評測

測試提示詞見 [`evals/evals.json`](evals/evals.json)。新批次上線前至少跑一次 `verify-all`。