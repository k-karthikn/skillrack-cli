"""Arithmetic captcha decoding facade for native SkillRack PNGs.

Exact bitmap decoding only; unknown glyphs/layouts, invalid images or a
missing Pillow return ``None`` so callers use the manual captcha fallback.
"""

from __future__ import annotations

from .captcha_bitmap import solve_captcha_bitmap


def solve_captcha_png(png_bytes: bytes) -> int | None:
    """Decode a native captcha PNG; ``None`` triggers the manual fallback."""
    return solve_captcha_bitmap(png_bytes)
