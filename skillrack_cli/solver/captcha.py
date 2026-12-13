"""Arithmetic captcha OCR assist (tesseract, with upscale fallback).

SkillRack renders the captcha inline as a base64 PNG containing a simple
arithmetic expression such as ``70+10=`` plus the user's id as noise.
Small glyphs occasionally defeat tesseract at native size (``+`` read as
``4``), so on a parse miss we retry on a 400%-upscaled copy via
ImageMagick when available. Returns ``None`` when nothing parses -- the
caller then falls back to a human (``--captcha-out`` + prompt / ``--captcha``).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

EXPR_RE = re.compile(r"(\d{1,4})\s*([+\-*xX×/])\s*(\d{1,4})\s*=")


def parse_expression(text: str) -> int | None:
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
        return a_i // b_i if b_i else None
    return None


def _run(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout or ""


def _ocr_file(path: Path) -> str:
    return _run(["tesseract", str(path), "stdout", "--psm", "6"])


def _upscaled(path: Path, workdir: Path) -> Path | None:
    tool = shutil.which("magick") or shutil.which("convert")
    if not tool:
        return None
    big = workdir / "captcha-big.png"
    _run([tool, str(path), "-resize", "400%", str(big)])
    return big if big.exists() else None


def solve_captcha_png(png_bytes: bytes) -> int | None:
    """OCR a captcha PNG; return the arithmetic answer or None."""
    if not png_bytes:
        return None
    with tempfile.TemporaryDirectory(prefix="skillrack-cap-") as tmp:
        workdir = Path(tmp)
        path = workdir / "captcha.png"
        path.write_bytes(png_bytes)
        answer = parse_expression(_ocr_file(path))
        if answer is not None:
            return answer
        big = _upscaled(path, workdir)
        if big is not None:
            return parse_expression(_ocr_file(big))
    return None
