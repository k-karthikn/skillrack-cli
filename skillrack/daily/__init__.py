"""Daily Challenge (DC) / Daily Test (DT) over httpx.

Both pages live at ``/faces/candidate/dailychallenge.xhtml?k=DC|DT`` and
share the codeprogram detail + captcha + free-editor flow (see docs/03).
The editor textarea has a generated name (not ``txtCode``) and the page
polls focus/blur (``mp1``) plus fullscreen: never mirror it in a browser.

A real Run submits today's attempt; only run with explicit approval.
"""

from .api import daily_path, get_daily, open_daily, parse_daily
from .models import (
    DAILY_KINDS,
    DAILY_PATH,
    DailyCompleted,
    DailyError,
    DailyNotEligible,
    DailyProgram,
)

__all__ = [
    "DAILY_KINDS",
    "DAILY_PATH",
    "DailyCompleted",
    "DailyError",
    "DailyNotEligible",
    "DailyProgram",
    "daily_path",
    "get_daily",
    "open_daily",
    "parse_daily",
]
