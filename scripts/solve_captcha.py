#!/usr/bin/env python3
"""Decode a SkillRack arithmetic captcha PNG with tesseract.

SkillRack renders the captcha inline as a base64 PNG that contains a simple
arithmetic expression such as "70+10=" plus the user's id as noise.

Usage:
    python3 scripts/solve_captcha.py captcha.png
    base64 -d < b64.txt | python3 scripts/solve_captcha.py -

Prints the computed integer answer (or exits non-zero if nothing parseable).
"""
from __future__ import annotations

import base64
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

EXPR_RE = re.compile(r"(\d{1,4})\s*([+\-*xX×/])\s*(\d{1,4})\s*=")


def _tesseract(path: str) -> str:
    out = subprocess.run(
        ["tesseract", path, "stdout", "--psm", "6"],
        capture_output=True,
        text=True,
        check=False,
    )
    return out.stdout or ""


def ocr_text(png_bytes: bytes) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "captcha.png")
        Path(path).write_bytes(png_bytes)
        text = _tesseract(path)
        if solve(text) is not None:
            return text
        # Small glyphs sometimes defeat tesseract at native size ('+' read
        # as '4'); retry on a 400%-upscaled copy when ImageMagick exists.
        import shutil

        tool = shutil.which("magick") or shutil.which("convert")
        if tool:
            big = str(Path(tmp) / "captcha-big.png")
            subprocess.run(
                [tool, path, "-resize", "400%", big],
                capture_output=True,
                check=False,
            )
            if Path(big).exists():
                return _tesseract(big)
        return text


def solve(text: str) -> int | None:
    matches = EXPR_RE.findall(text)
    if not matches:
        return None
    a, op, b = matches[-1]  # last line is the real challenge
    a_i, b_i = int(a), int(b)
    if op == "+":
        return a_i + b_i
    if op == "-":
        return a_i - b_i
    if op in "*xX×":
        return a_i * b_i
    if op == "/":
        return a_i // b_i
    return None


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
    text = ocr_text(png)
    answer = solve(text)
    if answer is None:
        print(f"could not parse captcha; ocr={text!r}", file=sys.stderr)
        return 1
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
