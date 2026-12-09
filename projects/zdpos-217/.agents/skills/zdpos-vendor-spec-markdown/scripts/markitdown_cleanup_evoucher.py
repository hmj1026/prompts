#!/usr/bin/env python3
"""Restructure markitdown eVoucher spec into readable Markdown."""
from __future__ import annotations

import re
from pathlib import Path

from work_dir import get_work_dir

_root = get_work_dir()
SRC = _root / "eVoucher_For_POS_v2.7.1_TW.md"
RAW = _root / "eVoucher_For_POS_v2.7.1_TW.md.raw"

MARGIN_NUMS = frozenset(
    str(n)
    for n in list(range(5, 280, 5))
    + [935, 940, 945, 950, 955]
)


def is_noise(line: str) -> bool:
    s = line.strip().replace("\f", "")
    if not s:
        return False
    if s in ("For Merchant", "CONFIDENTIAL", "2026/01/24"):
        return True
    if re.fullmatch(r"\d{1,2}/49", s):
        return True
    if s in MARGIN_NUMS:
        return True
    if re.fullmatch(r"Warning", s):
        return False
    # TOC dot leaders only
    if re.search(r"\.{10,}", s) and re.match(r"^\d+(\.\d+)*\.", s):
        return True
    return False


def heading_for(line: str) -> str | None:
    s = line.strip().replace("\f", "")
    m = re.match(r"^(\d+\.\d+\.\d+)\.\s*(.+?)(?:\s*\.{3,}.*)?$", s)
    if m:
        title = m.group(2).strip()
        if title.endswith("."):
            title = title[:-1].strip()
        return f"#### {m.group(1)}. {title}"
    m = re.match(r"^(\d+\.\d+)\.\s*(.+?)(?:\s*\.{3,}.*)?$", s)
    if m:
        title = m.group(2).strip()
        return f"### {m.group(1)}. {title}"
    m = re.match(
        r"^([1-4])\.\s+(Introduction|Principles|API List and Description|Appendix)\b",
        s,
    )
    if m:
        title = s.split(None, 1)[1] if " " in s else s
        title = re.sub(r"\s*\.{3,}.*$", "", title).strip()
        return f"## {m.group(1)}. {title}"
    return None


def slug(text: str) -> str:
    t = text.lower().strip()
    t = re.sub(r"[^\w\u4e00-\u9fff]+", "-", t, flags=re.UNICODE)
    return t.strip("-")[:80]


def merge_bullet_lines(lines: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("- ") or line.startswith("* "):
            out.append(line)
            i += 1
            continue
        # numbered list item continuation
        if re.match(r"^\d+\.\s", line) or re.match(r"^[A-Z]\.\s", line):
            out.append(line)
            i += 1
            continue
        out.append(line)
        i += 1
    return out


def fence_urls(block: list[str]) -> list[str]:
    """Group consecutive URLs / SOAP lines into a code block."""
    out: list[str] = []
    buf: list[str] = []
    url_re = re.compile(r"^https?://|^[A-Za-z]+Terminal$|^xml$|SOAPAction|\.svc$")

    def flush():
        nonlocal buf
        if buf:
            out.append("```")
            out.extend(buf)
            out.append("```")
            out.append("")
            buf = []

    for line in block:
        s = line.strip()
        if not s:
            flush()
            out.append("")
            continue
        if url_re.search(s) or s in ("xml", "json") or s.endswith(".svc"):
            buf.append(s)
        else:
            flush()
            out.append(line)
    flush()
    return out


def parse_response_codes(lines: list[str]) -> list[str]:
    """Insert note under 4.1; bilingual table kept as prose (PDF column order)."""
    out: list[str] = []
    inserted = False
    for ln in lines:
        out.append(ln)
        if not inserted and re.match(r"^### 4\.1\.\s*Response Code", ln):
            out.append("")
            out.append(
                "> Response Code 於 PDF 為雙欄中英對照表；以下保留原文條列，實作時請以 PDF 第 47–49 頁為準。"
            )
            out.append("")
            inserted = True
    return out


def refactor(text: str) -> str:
    raw_lines = text.replace("\f", "\n").splitlines()
    cleaned: list[str] = []
    skip_toc = False
    in_toc = False

    past_warning = False
    for line in raw_lines:
        if is_noise(line):
            continue
        s = line.strip()
        if s == "Content of Table":
            in_toc = True
            skip_toc = True
            continue
        if skip_toc and in_toc:
            h = heading_for(line)
            if h and h.startswith("## 1."):
                in_toc = False
                skip_toc = False
                cleaned.append(h)
                continue
            if h and h.startswith("###"):
                continue
            continue

        h = heading_for(line)
        if h:
            if h.startswith("## 1. Introduction"):
                past_warning = True
            cleaned.append("")
            cleaned.append(h)
            cleaned.append("")
            continue

        if not past_warning and re.match(r"^[1-4]\.\s+", s):
            cleaned.append(s)
            continue

        if re.match(r"^[12]\.\s+", s) and past_warning:
            cleaned.append(s)
            continue

        if s.startswith("") or s.startswith(""):
            cleaned.append(s)
            continue

        # bullet normalization
        if s.startswith("") or s.startswith("▪"):
            cleaned.append("- " + s.lstrip("▪ ").strip())
            continue

        cleaned.append(s)

    cleaned = merge_bullet_lines(cleaned)

    # collapse blank lines
    compact: list[str] = []
    blanks = 0
    for ln in cleaned:
        if not ln.strip():
            blanks += 1
            if blanks <= 1:
                compact.append("")
            continue
        blanks = 0
        compact.append(ln)

    compact = fence_urls(compact)

    # Title block
    header = [
        "# eVoucher for POS API 規格書（v2.7.1 TW）",
        "",
        "> 來源：`eVoucher_For_POS_v2.7.1_TW.pdf`（Edenred Taiwan）  ",
        "> 機密文件 — 僅供整合開發參考",
        "",
        "## 文件導覽",
        "",
        "- [1. Introduction](#1-introduction)",
        "- [2. Principles](#2-principles)",
        "- [3. API List and Description](#3-api-list-and-description)",
        "- [4.1 Response Code](#41-response-code)",
        "",
        "---",
        "",
    ]

    # Insert headings slug-friendly (markdown auto anchors vary; keep simple)
    body = "\n".join(compact).strip() + "\n"
    body = parse_response_codes(body.splitlines())
    if isinstance(body, list):
        body = "\n".join(body).strip() + "\n"

    # Security principles summary after ## 2. Principles
    sec_mermaid = (
        "\n```mermaid\nflowchart TB\n"
        "  L1[Level 1: HTTPS / TLS 1.2+]\n"
        "  L2[Level 2: Checksum MD5]\n"
        "  L3[Level 3: 券號 3-DES + Base64 Hex]\n"
        "  L1 --> L2 --> L3\n```\n"
    )
    body = body.replace(
        "## 2. Principles",
        "## 2. Principles" + sec_mermaid,
        1,
    )

    return "\n".join(header) + body


def main() -> None:
    src_path = RAW
    if not src_path.exists():
        raise SystemExit(f"Missing source backup: {RAW}")
    text = src_path.read_text(encoding="utf-8", errors="replace")
    out = refactor(text)
    SRC.write_text(out, encoding="utf-8")
    print(f"Wrote {SRC} ({len(out)} bytes) from {src_path.name}")


if __name__ == "__main__":
    main()