"""Fast deterministic decoder for native SkillRack arithmetic captcha PNGs.

SkillRack renders captchas as 350x50, two-color, fixed pixel-font images:
line 1 is the account id noise (``<roll>@vec``); line 2 is ``A+B=``.  We crop
the bottom band, split glyphs by column runs, and look up exact glyph bitmaps
in a small embedded table.  Unknown shapes or syntax return ``None`` so the
caller can fall back to the manual prompt (never a blind guess).
"""

from __future__ import annotations

import re
from io import BytesIO

# Exact observed glyph bitmaps ('#' = foreground). Rows separated by '/'.
_GLYPHS = {
    "0": ".####./.#..#./#....#/#....#/#....#/#....#/#....#/.#..#./.####.",
    "1": "###../..#../..#../..#../..#../..#../..#../..#../#####",
    "2": ".####./#...##/.....#/.....#/....#./...#../..#.../.#..../######",
    "3": ".####./#....#/.....#/.....#/..###./.....#/.....#/#....#/.####.",
    "4": "...##./...##./..#.#./.#..#./.#..#./#...#./######/....#./....#.",
    "5": "#####./#...../#...../#####./....##/.....#/.....#/#...##/.####.",
    "6": "..###./.#...#/#...../#.###./##..##/#....#/#....#/.#..##/.####.",
    "7": "######/.....#/....#./....#./...#../...#../..#.../..#.../.#....",
    "8": ".####./#....#/#....#/#....#/.####./#....#/#....#/#....#/.####.",
    "9": ".####./##..#./#....#/#....#/##..##/.###.#/.....#/#...#./.###..",
    "+": "...#.../...#.../...#.../#######/...#.../...#.../...#...",
    "=": "########/......../########",
}
_LUT = [0] * 128 + [255] * 128  # threshold at 128 (L -> L)
_EXPR_RE = re.compile(r"(\d+)\+(\d+)")


def _key(rows: tuple[bytes, ...]) -> tuple[int, int, tuple[bytes, ...]]:
    return (len(rows[0]), len(rows), rows)


def _build_templates() -> dict[tuple[int, int, tuple[bytes, ...]], str]:
    templates = {}
    for char, spec in _GLYPHS.items():
        rows = tuple(
            bytes(255 if cell == "#" else 0 for cell in row)
            for row in spec.split("/")
        )
        templates[_key(rows)] = char
    return templates


TEMPLATES = _build_templates()


def _load_band(png_bytes: bytes) -> tuple[bytes, int, int] | None:
    try:
        from PIL import Image  # optional: degrades gracefully if absent
    except ImportError:
        return None
    if not png_bytes:
        return None
    try:
        with Image.open(BytesIO(png_bytes)) as image:
            gray = image.convert("L")
            width, height = gray.size
            band = gray.crop((0, int(height * 0.45), width, height)).point(_LUT)
    except (OSError, ValueError):  # invalid/truncated PNG
        return None
    bbox = band.getbbox()
    if bbox is None:
        return None
    crop = band.crop(bbox)
    width, height = crop.size
    return crop.tobytes(), width, height


def _column_runs(has_ink: list[bool]) -> list[tuple[int, int]]:
    runs = []
    in_run = False
    start = 0
    for x, ink in enumerate(has_ink):
        if ink and not in_run:
            start = x
            in_run = True
        elif not ink and in_run:
            runs.append((start, x - 1))
            in_run = False
    if in_run:
        runs.append((start, len(has_ink) - 1))
    return runs


def _glyph_key(
    data: bytes, width: int, height: int, x0: int, x1: int
) -> tuple[int, int, tuple[bytes, ...]]:
    ys = [
        y
        for y in range(height)
        if any(data[y * width + x0 : y * width + x1 + 1])
    ]
    gy0, gy1 = min(ys), max(ys)
    rows = tuple(
        data[y * width + x0 : y * width + x1 + 1] for y in range(gy0, gy1 + 1)
    )
    return _key(rows)


def _segment_glyphs(
    png_bytes: bytes,
) -> list[tuple[int, int, tuple[bytes, ...]]] | None:
    band = _load_band(png_bytes)
    if band is None:
        return None
    data, width, height = band
    has_ink = [any(data[x::width]) for x in range(width)]
    return [
        _glyph_key(data, width, height, x0, x1)
        for x0, x1 in _column_runs(has_ink)
    ]


def decode_expression(png_bytes: bytes) -> str | None:
    """Return the bottom-line expression (e.g. ``79+1=``) or None if unknown."""
    glyphs = _segment_glyphs(png_bytes)
    if not glyphs:
        return None
    chars: list[str] = []
    for key in glyphs:
        char = TEMPLATES.get(key)
        if char is None:
            return None
        chars.append(char)
        if char == "=":
            break
    text = "".join(chars)
    if not text.endswith("="):
        return None
    if not _EXPR_RE.fullmatch(text[:-1]):
        return None
    return text


def solve_captcha_bitmap(png_bytes: bytes) -> int | None:
    """Return A+B for a native SkillRack captcha PNG, else None."""
    text = decode_expression(png_bytes)
    if text is None:
        return None
    match = _EXPR_RE.fullmatch(text[:-1])
    if match is None:
        return None
    return int(match.group(1)) + int(match.group(2))
