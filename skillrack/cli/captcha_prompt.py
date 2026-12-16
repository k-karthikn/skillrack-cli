"""Shared human captcha fallback for CLI commands and interactive mode.

The raw PNG is already saved by ``solver.captcha_entry``; this helper shows
the failure + image path/folder and asks for the numeric answer. Returning
``None`` (blank/EOF/non-TTY) lets the caller report CaptchaRequired and
continue its loop instead of crashing.
"""

from __future__ import annotations

import sys

from ..solver.captcha_store import CaptchaChallenge


def describe(challenge: CaptchaChallenge) -> None:
    print(
        "captcha decode failed; raw image saved to "
        f"{challenge.image_path}",
        file=sys.stderr,
    )
    print(f"image folder: {challenge.directory}", file=sys.stderr)


def prompt_for_captcha(challenge: CaptchaChallenge, *, prompter=None) -> int | None:
    """Show saved-image location and return a numeric answer or None."""
    describe(challenge)
    if prompter is None and not sys.stdin.isatty():
        return None
    for _ in range(3):
        try:
            if prompter is not None:
                raw = str(prompter.text("Captcha answer (blank to skip): ") or "")
            else:
                raw = input("captcha answer (blank to skip): ")
        except (EOFError, KeyboardInterrupt):
            return None
        raw = raw.strip()
        if not raw:
            return None
        digits = raw.lstrip("-")
        if digits.isdigit():
            return int(raw)
        print("enter the numeric answer, or press Enter to skip", file=sys.stderr)
    return None
