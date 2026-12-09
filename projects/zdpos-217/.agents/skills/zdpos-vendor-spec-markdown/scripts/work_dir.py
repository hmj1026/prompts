"""Resolve vendor-doc working directory (PDF/MD batch folder)."""
from __future__ import annotations

import os
from pathlib import Path


def get_work_dir() -> Path:
    raw = os.environ.get("ZDPOS_VENDOR_DOC_WORKDIR")
    if raw:
        return Path(raw).resolve()
    return Path.cwd().resolve()