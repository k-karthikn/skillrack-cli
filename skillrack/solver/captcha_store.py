"""Captcha fallback storage: save the raw PNG and expose a challenge.

When automatic decoding cannot read a captcha (missing Pillow, unsupported
image, or unknown glyph), the raw image is written to a folder so a human can
solve it without restarting the program:

- default folder: ``$SKILLRACK_CAPTCHA_DIR`` or ``captcha-shots/`` (cwd);
- ``--captcha-out PATH`` overrides with an exact file path;
- library callers receive a ``CaptchaChallenge`` (or ``CaptchaRequired``)
  with ``image_path`` and ``directory`` and can retry with the answer.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CAPTCHA_DIR = "captcha-shots"


@dataclass(frozen=True)
class CaptchaChallenge:
    """Saved captcha image awaiting a human answer."""

    png: bytes
    image_path: Path
    directory: Path
    program_id: int | None = None

    def __bytes__(self) -> bytes:
        return self.png


def default_dir() -> Path:
    override = os.environ.get("SKILLRACK_CAPTCHA_DIR")
    return Path(override).expanduser() if override else Path(DEFAULT_CAPTCHA_DIR)


def _safe_tag(program_id: int | None) -> str:
    tag = "unknown" if program_id is None else str(program_id)
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", tag).strip("-") or "unknown"


def save_captcha_image(
    png: bytes,
    *,
    directory: str | Path | None = None,
    program_id: int | None = None,
) -> Path:
    """Write raw captcha PNG to a unique file; returns the saved path."""
    folder = Path(directory).expanduser() if directory else default_dir()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = f"captcha-{_safe_tag(program_id)}-{stamp}"
    path = folder / f"{base}.png"
    seq = 1
    while path.exists():
        path = folder / f"{base}-{seq}.png"
        seq += 1
    path.write_bytes(png)
    return path


def save_captcha_out(png: bytes, target: str | Path) -> Path:
    """Write the captcha to an explicit ``--captcha-out`` path."""
    path = Path(target).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return path
