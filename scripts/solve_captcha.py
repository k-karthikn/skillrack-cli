#!/usr/bin/env python3
"""Decode a SkillRack arithmetic captcha PNG.

Thin wrapper over ``skillrack_cli.solver.captcha`` so the script and the
CLI always use the same preprocessing/consensus logic (single source of
truth).

Usage:
    uv run python scripts/solve_captcha.py captcha.png
    base64 -d < b64.txt | uv run python scripts/solve_captcha.py -

Prints the integer answer, or exits non-zero when the captcha is ambiguous.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

from skillrack_cli.solver.captcha import solve_captcha_png


def main() -> int:
    src = sys.argv[1] if len(sys.argv) > 1 else "-"
    if src == "-":
        raw = sys.stdin.buffer.read().strip()
        # tolerate a full data: URI or a bare base64 string
        if raw.startswith(b"data:"):
            raw = raw.split(b",", 1)[1]
        png = base64.b64decode(raw + b"=" * (-len(raw) % 4))
    else:
        png = Path(src).read_bytes()
    answer = solve_captcha_png(png)
    if answer is None:
        print("could not solve captcha (ambiguous or unreadable)", file=sys.stderr)
        return 1
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
