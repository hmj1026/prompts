# 供應商文件類型與產物

| 類型 | 典型來源 | 產物 MD | 特殊步驟 |
| --- | --- | --- | --- |
| **eVoucher API 規格** | `eVoucher_For_POS_*.pdf` | `eVoucher_For_POS_*.md` | cleanup → format API tables → restructure → SOAP 附錄 |
| **每日對帳規格** | `每日對帳檔規格書_*.pdf` | 同主檔名 `.md` | `pdftohtml -xml` 還原紅字必填；SFTP／檔名字 table |
| **對帳範例** | `*_result.csv` | `*_result.md` | CP950 讀取、必填驗證、可產 UTF-8-BOM CSV |
| **整合 Kick off** | `POS整合說明_*.pdf` | 手排結構 MD | markitdown 無法還原流程圖 → Mermaid；無自動腳本 |

## 工作目錄約定

同一批次放在一個資料夾（例：`.claude/attachments/20261208_2/`）：

- `*.pdf` — 權威來源
- `*.pdf.md.raw` 或 `*.md.raw` — markitdown 快照（**勿覆寫**為最終 MD）
- `*.md` — 結構化交付
- `ALL_verification_report.md` — 總驗證報告

## 參考批次

`zdpos-217/.claude/attachments/20261208_2/`（eVoucher v2.7.1 TW、每日對帳、Kick off）。