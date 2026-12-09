#!/usr/bin/env python3
"""CLI entry for zdpos vendor PDF → structured Markdown pipeline."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def _set_root(root: Path) -> Path:
    root = root.resolve()
    os.environ["ZDPOS_VENDOR_DOC_WORKDIR"] = str(root)
    return root


def _run_script(script: str) -> int:
    proc = subprocess.run([sys.executable, str(SCRIPT_DIR / script)], check=False)
    return proc.returncode


def cmd_extract(args: argparse.Namespace) -> int:
    root = _set_root(args.root)
    if args.files:
        files = []
        for f in args.files:
            p = Path(f)
            files.append(p if p.is_absolute() else root / p)
    else:
        files = sorted(root.glob("*.pdf"))
    if not files:
        print("No PDF files found.", file=sys.stderr)
        return 1
    for pdf in files:
        raw = root / f"{pdf.stem}.md.raw" if args.raw_suffix else Path(str(pdf) + ".md.raw")
        print(f"markitdown: {pdf} -> {raw}")
        subprocess.run(["markitdown", str(pdf), "-o", str(raw)], check=True)
    return 0


def _script_cmd(script: str):
    def _inner(args: argparse.Namespace) -> int:
        _set_root(args.root)
        return _run_script(script)

    return _inner


def main() -> int:
    parser = argparse.ArgumentParser(description="zdpos vendor spec Markdown pipeline")
    parser.add_argument(
        "--root",
        type=Path,
        required=True,
        help="Working folder (PDFs, .md.raw, output .md, CSV)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract", help="PDF → .md.raw via markitdown")
    p_ext.add_argument("files", nargs="*", help="PDF basenames (default: all *.pdf in --root)")
    p_ext.add_argument(
        "--raw-suffix",
        action="store_true",
        help="Use <stem>.md.raw instead of <name>.pdf.md.raw",
    )
    p_ext.set_defaults(func=cmd_extract)

    steps = [
        ("cleanup-evoucher", "markitdown_cleanup_evoucher.py"),
        ("format-api-tables", "format_evoucher_api_tables.py"),
        ("restructure-evoucher", "restructure_evoucher_doc.py"),
        ("verify-pdf", "verify_md_vs_pdf.py"),
        ("verify-all", "verify_all.py"),
    ]
    for cmd_name, script in steps:
        sub.add_parser(cmd_name).set_defaults(func=_script_cmd(script))

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())