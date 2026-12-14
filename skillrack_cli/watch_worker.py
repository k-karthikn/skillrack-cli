"""Sync Playwright watch session (worker-thread only; see watch facade)."""
from __future__ import annotations

from pathlib import Path

import httpx

from .config import config_dir
from .solver.captcha import solve_captcha_png

TRACKSHOME_URL = "/faces/candidate/trackshome.xhtml"
CODETUTOR_URL = "/faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR"

class WatchError(RuntimeError):
    pass

class _SyncWatchSession:
    def __init__(
        self,
        client: httpx.Client,
        *,
        shot_dir: str | Path = "watch-shots",
        headed: bool = True,
        pause_s: float = 2.5,
    ) -> None:
        self._client = client
        self.shot_dir = Path(shot_dir)
        self.headed = headed
        self.pause_s = pause_s
        self._pw = None
        self._context = None
        self._page = None
        self._seq = 0

    def start(self) -> "BrowserWatch":
        try:
            from playwright.sync_api import sync_playwright  # noqa: PLC0415
        except ImportError as exc:
            raise WatchError(
                "playwright is not installed (pip install playwright)"
            ) from exc
        profile = config_dir() / "watch-profile"
        profile.mkdir(parents=True, exist_ok=True)
        self._pw = sync_playwright().start()
        kwargs: dict = {}
        # Prefer system Chromium when present (avoids bundled download).
        import shutil  # noqa: PLC0415

        exe = shutil.which("chromium") or shutil.which("google-chrome")
        if exe:
            kwargs["executable_path"] = exe
        self._context = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(profile), headless=not self.headed, **kwargs
        )
        self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        self._ensure_logged_in()
        return self

    def _ensure_logged_in(self) -> None:
        from .watch_mirror import ensure_logged_in  # noqa: PLC0415

        ensure_logged_in(self)

    def stop(self) -> None:
        try:
            if self._context is not None:
                self._context.close()
            if self._pw is not None:
                self._pw.stop()
        except Exception:
            pass
        self._pw = self._context = self._page = None

    def __enter__(self) -> "BrowserWatch":
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()


    def screenshot(self, label: str) -> None:
        if self._page is None:
            return
        try:
            self.shot_dir.mkdir(parents=True, exist_ok=True)
            self._seq += 1
            target = self.shot_dir / f"{self._seq:02d}-{label}.png"
            self._page.screenshot(path=str(target))
        except Exception:
            pass

    def goto(self, url: str, label: str = "page") -> None:
        if self._page is None:
            raise WatchError("watch browser not started")
        if url.startswith("/"):
            url = str(self._client.base_url).rstrip("/") + url
        self._page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        self._page.wait_for_timeout(int(self.pause_s * 1000))
        self.screenshot(label)

    def click_id(self, element_id: str, label: str = "click") -> None:
        self._page.evaluate(
            "(id) => document.getElementById(id)?.click()", element_id
        )
        self._page.wait_for_timeout(int(self.pause_s * 1000))
        self.screenshot(label)

    def click_nth(self, prefix: str, suffix: str, index: int, label: str) -> None:
        self._page.evaluate(
            """([p, s, n]) => {
              const all = [...document.querySelectorAll('[id^="' + p + '"]')]
                .filter(e => e.id.endsWith(s));
              if (all[n]) all[n].click();
            }""",
            [prefix, suffix, index],
        )
        self._page.wait_for_timeout(int(self.pause_s * 1000))
        self.screenshot(label)

    def click_level(self, level: int, label: str = "level") -> None:
        self._page.evaluate(
            """(n) => {
              const re = new RegExp('[?&]lev=' + n + '(&|$)');
              const a = [...document.querySelectorAll('a[href]')]
                .find(a => re.test(a.href));
              if (a) a.click();
            }""",
            level,
        )
        self._page.wait_for_timeout(int(self.pause_s * 1000))
        self.screenshot(label)

    def fill_captcha(self) -> None:
        from .watch_mirror import fill_captcha as _fill  # noqa: PLC0415

        _fill(self)

    # Mirrors delegated to watch_mirror.

    def mirror_to_gate(self, **kwargs) -> None:
        from .watch_mirror import mirror_to_gate as _m  # noqa: PLC0415

        _m(self, **kwargs)

    def mirror_to_editor(self, **kwargs) -> None:
        from .watch_mirror import mirror_to_editor as _m  # noqa: PLC0415

        _m(self, **kwargs)

from .watch_mirror import watch_session  # noqa: E402,F401
