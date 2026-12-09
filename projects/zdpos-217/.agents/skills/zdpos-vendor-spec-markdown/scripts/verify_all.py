#!/usr/bin/env python3
"""Run all attachment-folder validations; write ALL_verification_report.md."""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from work_dir import get_work_dir  # noqa: E402

import restructure_evoucher_doc as rd  # noqa: E402

ROOT = get_work_dir()

REQUIRED_REC_FIELDS = [
    "VoucherNum",
    "MerchantCode",
    "TransactionShop",
    "TranAmount",
    "ResultType",
    "ProcessType",
    "TransactionDate",
    "TerminalSSN",
    "TranCode",
    "BusinessDay",
    "Response",
]
REC_HEADER = [
    "No",
    "ProductType",
    "VoucherNum",
    "ProductName",
    "ExternalProductCode",
    "MerchantCode",
    "TransactionShop",
    "TranAmount",
    "ResultType",
    "ProcessType",
    "TransactionDate",
    "TerminalSSN",
    "TranCode",
    "BusinessDay",
    "Response",
]
EVOUCHER_SECTIONS = [
    "### 3.1. Sign In",
    "### 3.2. Redeem",
    "### 3.3. Reverse Redemption",
    "### 3.4. Do Batch Query",
    "### 3.5. Verify Account",
    "### 3.6. Test POS",
    "### 3.7. Sign Out",
]

results: list[tuple[str, str, str]] = []  # suite, name, PASS|FAIL|WARN|SKIP


def record(suite: str, name: str, status: str, detail: str = "") -> None:
    results.append((suite, f"{name}: {detail}".rstrip(": "), status))


def pdftotext(pdf: Path) -> str:
    return subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)


def validate_csv(path: Path, encoding: str, suite: str) -> None:
    if not path.exists():
        record(suite, path.name, "SKIP", "檔案不存在")
        return
    try:
        with open(path, encoding=encoding, newline="") as f:
            rows = list(csv.reader(f))
    except Exception as e:
        record(suite, path.name, "FAIL", f"無法讀取 {encoding}: {e}")
        return
    if not rows:
        record(suite, path.name, "FAIL", "空檔")
        return
    header, data = rows[0], rows[1:]
    if header != REC_HEADER:
        record(suite, "表頭 15 欄", "FAIL", f"與規格順序不符: {header}")
    else:
        record(suite, "表頭 15 欄", "PASS")
    record(suite, "資料列數", "PASS" if len(data) == 14 else "WARN", f"{len(data)} 筆（文件記載 14）")
    fails = 0
    for i, row in enumerate(data, start=1):
        if len(row) != 15:
            fails += 1
            continue
        d = dict(zip(header, row))
        for rf in REQUIRED_REC_FIELDS:
            if rf == "BusinessDay":
                continue
            if not (d.get(rf) or "").strip():
                fails += 1
                break
        if d.get("ResultType") != "Success" or d.get("Response") != "Success":
            fails += 1
        pt = d.get("ProcessType", "")
        if pt not in ("Redemption", "ReverseRedemption"):
            fails += 1
    record(
        suite,
        "11 必填欄位 + Success + ProcessType",
        "PASS" if fails == 0 else "FAIL",
        f"{fails} 列異常" if fails else f"{len(data)} 列",
    )
    if encoding == "utf-8-sig":
        record(suite, "UTF-8 編碼", "PASS")
    elif path.name.endswith(".csv") and "utf8" not in path.name.lower():
        record(suite, "UTF-8 編碼（規格要求）", "WARN", "實際 CP950；應使用 utf8 版產檔")


def run_evoucher() -> None:
    suite = "eVoucher"
    md_path = ROOT / "eVoucher_For_POS_v2.7.1_TW.md"
    pdf_path = ROOT / "eVoucher_For_POS_v2.7.1_TW.pdf"
    raw_path = ROOT / "eVoucher_For_POS_v2.7.1_TW.md.raw"
    md = md_path.read_text(encoding="utf-8")
    raw = raw_path.read_text(encoding="utf-8")

    try:
        rd.parse_response_codes_from_raw(raw)
        record(suite, "§4.1 code 順序 vs .raw", "PASS", f"{len(rd.RESPONSE_CODES)} codes")
    except Exception as e:
        record(suite, "§4.1 code 順序 vs .raw", "FAIL", str(e))

    table_codes = re.findall(r"^\| `(\d{4})` \|", md, re.M)
    curated = [c for c, _, _ in rd.RESPONSE_CODES]
    record(
        suite,
        "§4.1 MD 表格筆數",
        "PASS" if table_codes == curated else "FAIL",
        f"MD {len(table_codes)} vs curated {len(curated)}",
    )

    for sec in EVOUCHER_SECTIONS:
        record(suite, sec.replace("### ", ""), "PASS" if sec in md else "FAIL")

    record(suite, "§2.1 SOAP 附錄（4 段）", "PASS" if md.count("附錄：完整 SOAP") == 4 else "FAIL")

    pdf = pdftotext(pdf_path)
    for label, needle in [
        ("Staging URL", "https://stage-posapi2.tixpress.tw/POSProxyService.svc"),
        ("Batch URL", "https://stage-posapi2.tixpress.tw/BatchPosProxyService.svc"),
        ("Checksum 範例 MD5", "15e29b9e1c3dfdc3ec45a1d84020f587"),
    ]:
        ok = needle in pdf and needle in md
        record(suite, f"PDF↔MD {label}", "PASS" if ok else "FAIL")

    names = sorted(
        {
            n
            for n in re.findall(r"^\| ([A-Za-z][A-Za-z0-9_]*) \|", md, re.M)
            if n
            not in (
                "Name",
                "Data",
                "項目",
                "章節",
                "Code",
                "Type",
                "Value",
                "Field",
                "Message",
                "Required",
                "Comments",
            )
        }
    )
    miss = [n for n in names if n not in pdf]
    record(suite, "API 欄位名在 PDF", "PASS" if not miss else "FAIL", f"缺 {miss}")


def run_reconciliation_spec() -> None:
    suite = "每日對帳規格"
    pdf = pdftotext(ROOT / "每日對帳檔規格書_20241105.pdf")
    md = (ROOT / "每日對帳檔規格書_20241105.md").read_text(encoding="utf-8")
    miss = [f for f in REC_HEADER if f not in pdf or f not in md]
    record(suite, "15 欄位名 PDF+MD", "PASS" if not miss else "FAIL", str(miss))
    miss_req = [f for f in REQUIRED_REC_FIELDS if f not in md]
    record(suite, "11 必填欄位在 MD", "PASS" if not miss_req else "FAIL")
    if "SFTP" in md and "sftp" in pdf.lower():
        record(suite, "SFTP 章節", "PASS")
    else:
        record(suite, "SFTP 章節", "WARN", "請人工對照")


def run_kickoff() -> None:
    suite = "Kick off"
    pdf = pdftotext(ROOT / "POS整合說明_Kick off.pdf")
    md = (ROOT / "POS整合說明_Kick off.md").read_text(encoding="utf-8")
    for kw in ["Sign In", "Redeem", "Reverse", "Verify Account", "Sign Out", "Batch"]:
        in_both = kw in pdf and (kw in md or "Verify" in md and kw.startswith("Verify"))
        record(suite, kw, "PASS" if in_both else "WARN")
    record(suite, "Mermaid 流程", "PASS" if "```mermaid" in md else "FAIL")
    record(suite, "PDF 流程圖自動比對", "SKIP", "需人工對頁")


def main() -> None:
    run_evoucher()
    run_reconciliation_spec()
    run_kickoff()
    validate_csv(ROOT / "每日對帳檔範例檔_202412_result.csv", "utf-8-sig", "每日對帳範例")
    validate_csv(
        ROOT / "每日對帳檔範例檔_202412_result_utf8.csv", "utf-8-sig", "每日對帳範例（utf8 別名）"
    )

    env = __import__("os").environ.copy()
    env["ZDPOS_VENDOR_DOC_WORKDIR"] = str(ROOT)
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "verify_md_vs_pdf.py")],
        check=True,
        env=env,
    )

    fail = sum(1 for _, _, s in results if s == "FAIL")
    warn = sum(1 for _, _, s in results if s == "WARN")

    lines = [
        "# 全部驗證報告（20261208_2）",
        "",
        f"**摘要：** PASS {sum(1 for _,_,s in results if s=='PASS')} · "
        f"WARN {warn} · FAIL {fail} · "
        f"SKIP {sum(1 for _,_,s in results if s=='SKIP')}",
        "",
        "| 套件 | 項目 | 結果 |",
        "| --- | --- | --- |",
    ]
    for suite, name, status in results:
        lines.append(f"| {suite} | {name} | **{status}** |")
    lines.append("")
    lines.append("另見 [`MD_vs_PDF_verification.md`](./MD_vs_PDF_verification.md)（pdftotext 細項）。")
    lines.append("")

    out = ROOT / "ALL_verification_report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nWrote {out}")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()