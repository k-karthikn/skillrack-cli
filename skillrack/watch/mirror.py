"""Watch mirror flows: replay drill-downs in the headed browser."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .facade import BrowserWatch

TRACKSHOME_URL = "/faces/candidate/trackshome.xhtml"
CODETUTOR_URL = "/faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR"

def drill_to_gate(
    watcher: "BrowserWatch", *, level: int, category: int, track: int,
    set_index: int, final_button_id: str,
) -> None:
    if level == 1:
        watcher.goto(CODETUTOR_URL, "tutorials")
    else:
        watcher.goto(TRACKSHOME_URL, "home")
        watcher.click_level(level)
    watcher.click_nth("pkglistform:cttbl:", ":j_id_41", category, "category")
    watcher.click_nth("pkglistform:j_id_49:", ":j_id_4h", track, "track")
    if level == 1:
        watcher.click_id(final_button_id, "chapter")
    else:
        watcher.click_id(f"cttbl:{set_index}:j_id_4u", "set")
        watcher.click_id(final_button_id, "problem")

def mirror_to_gate(watcher: "BrowserWatch", **kwargs) -> None:
    drill_to_gate(watcher, **kwargs)

def mirror_to_editor(watcher: "BrowserWatch", **kwargs) -> None:
    drill_to_gate(watcher, **kwargs)
    watcher.fill_captcha()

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

def fill_captcha(watcher: "BrowserWatch") -> None:
    import base64
    import binascii

    from ..solver.captcha import solve_captcha_png
    from .facade import WatchError

    src = watcher._page.evaluate(
        "() => { const i = document.querySelector('img[src^=\"data:image/png\"]');"
        " return i ? i.src : null; }"
    )
    if not src:
        raise WatchError("no captcha image in watch browser")
    payload = "".join(src.split(",", 1)[1].split())
    payload += "=" * (-len(payload) % 4)
    try:
        png = base64.b64decode(payload)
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
    watcher._page.wait_for_timeout(3500)
    watcher.screenshot("editor")

@contextmanager
def watch_session(
    client,
    *,
    enabled: bool = True,
    shot_dir: str | Path = "watch-shots",
    headed: bool = True,
) -> Iterator["BrowserWatch | None"]:
    """Yield a started BrowserWatch, or None when disabled/unavailable."""
    if not enabled:
        yield None
        return
    from .facade import BrowserWatch  # noqa: PLC0415

    watcher = BrowserWatch(client, shot_dir=shot_dir, headed=headed)
    try:
        watcher.start()
    except Exception as exc:
        import sys  # noqa: PLC0415

        print(f"watch unavailable: {exc}", file=sys.stderr)
        yield None
        return
    try:
        yield watcher
    finally:
        watcher.stop()

def ensure_logged_in(watcher) -> None:
    """Log the watch browser in with keyring credentials (its own session).

    Cookie-syncing the httpx session instead would make both clients
    share one server session and corrupt each other's ViewState.
    """
    from ..credentials import get_password, saved_username
    from .facade import WatchError

    base = str(watcher._client.base_url).rstrip("/")
    watcher._page.goto(base + "/faces/ui/profile.xhtml",
                       wait_until="domcontentloaded", timeout=60_000)
    if watcher._page.evaluate("() => (document.body.innerText||'').includes('Logout')"):
        return
    username = saved_username()
    password = get_password(username)
    if not username or not password:
        raise WatchError("watch browser not logged in and no stored credentials")
    watcher._page.evaluate(
        """([u, p]) => {
          const user = document.querySelector('input[name="j_username"]');
          const pass = document.querySelector('input[name="j_password"]');
          const form = document.querySelector('form[action*="j_security"]')
            || document.querySelector('form');
          if (!user || !pass || !form) return;
          user.value = u; pass.value = p;
          form.action = location.origin + '/j_security_check';
          const btn = form.querySelector('button[type="submit"], input[type="submit"]');
          if (btn) btn.click(); else form.submit();
        }""",
        [username, password],
    )
    watcher._page.wait_for_timeout(4000)
    if not watcher._page.evaluate(
        "() => (document.body.innerText||'').includes('Logout')"
    ):
        raise WatchError("watch browser login failed")
