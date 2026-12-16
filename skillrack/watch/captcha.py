"""Watch captcha helpers: cookie conversion + captcha image submit."""

from __future__ import annotations

import base64
import binascii
from typing import TYPE_CHECKING

from ..solver.captcha import solve_captcha_png
from .ops import WatchError

if TYPE_CHECKING:
    from .facade import BrowserWatch

CAPTCHA_SUBMIT_WAIT_MS = 3500


def playwright_cookies(jar) -> list[dict]:
    """httpx cookie jar -> Playwright add_cookies() dicts (pure, tested)."""
    cookies = []
    for cookie in jar:
        entry = {
            "name": cookie.name,
            "value": cookie.value,
            "domain": cookie.domain or "",
            "path": cookie.path or "/",
            "secure": bool(cookie.secure),
        }
        if cookie.expires:
            entry["expires"] = cookie.expires
        cookies.append(entry)
    return cookies


def fill_captcha(watcher: BrowserWatch) -> None:
    src = watcher._page.evaluate(
        "() => { const i = document.querySelector('img[src^=\"data:image/png\"]');"
        " return i ? i.src : null; }"
    )
    if not src:
        raise WatchError("no captcha image in watch browser")
    prefix, sep, data = src.partition(",")
    if not sep or not prefix.startswith("data:image/png"):
        raise WatchError("unexpected captcha image source")
    payload = "".join(data.split())
    payload += "=" * (-len(payload) % 4)
    try:
        png = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise WatchError("captcha image decode failed") from exc
    answer = solve_captcha_png(png)
    if answer is None:
        raise WatchError("captcha decode failed in watch browser")
    watcher._page.evaluate(
        "(a) => { document.querySelector('input[name=\"capval\"]').value = a;"
        " document.getElementById('proceedbtn').click(); }",
        str(answer),
    )
    watcher._page.wait_for_timeout(CAPTCHA_SUBMIT_WAIT_MS)
    watcher.screenshot("editor")
