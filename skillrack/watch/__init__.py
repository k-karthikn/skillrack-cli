"""Headed-browser watch mirror: facade, worker, page ops, flows, discovery.

Public entry points used by the CLI: ``BrowserWatch`` (facade) and
``watch_session``. ``browser`` holds the platform guard/browser lookup.
"""

from . import browser  # discovery helpers + test patch point
from .captcha import fill_captcha, playwright_cookies
from .facade import BrowserWatch, WatchError
from .mirror import (
    ensure_logged_in,
    mirror_to_editor,
    mirror_to_gate,
    watch_session,
)

__all__ = [
    "BrowserWatch",
    "WatchError",
    "browser",
    "ensure_logged_in",
    "fill_captcha",
    "mirror_to_editor",
    "mirror_to_gate",
    "playwright_cookies",
    "watch_session",
]
