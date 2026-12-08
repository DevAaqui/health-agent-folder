#!/usr/bin/env python3
"""Show where the case stands: each stage and the first line of its check.md.

    python _tools/status.py

Reads only what is on disk. Standard library only.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for stage in sorted(p for p in (ROOT / "stages").iterdir() if p.is_dir()):
    check = stage / "output" / "check.md"
    text = check.read_text(encoding="utf-8").strip() if check.is_file() else ""
    print(f"{stage.name}: {text.splitlines()[0] if text else 'no check yet'}")
