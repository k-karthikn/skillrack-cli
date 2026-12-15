"""Sync Playwright watch session (worker-thread only; see watch facade)."""
from __future__ import annotations

from pathlib import Path

import httpx

from .config import config_dir
from .solver.captcha import solve_captcha_png
from .watch_ops import WatchError, WatchOps

TRACKSHOME_URL = "/faces/candidate/trackshome.xhtml"
CODETUTOR_URL = "/faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR"


class _SyncWatchSession(WatchOps):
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
        from .watch_browser import watch_unsupported_reason  # noqa: PLC0415

        reason = watch_unsupported_reason()
        if reason:
            raise WatchError(reason)
        try:
            from playwright.sync_api import sync_playwright  # noqa: PLC0415
        except ImportError as exc:
            raise WatchError(
                "playwright is not installed (optional extra: "
                "uv sync --extra watch / pip install 'skillrack-cli[watch]')"
            ) from exc
        profile = config_dir() / "watch-profile"
        profile.mkdir(parents=True, exist_ok=True)
        self._pw = sync_playwright().start()
        kwargs: dict = {}
        # Prefer an installed Chromium-family browser (avoids the bundled
        # download); fall back to Playwright's own Chromium when absent.
        from .watch_browser import find_browser  # noqa: PLC0415

        exe = find_browser()
        if exe:
            kwargs["executable_path"] = exe
        try:
            self._context = self._pw.chromium.launch_persistent_context(
                user_data_dir=str(profile), headless=not self.headed, **kwargs
            )
        except Exception as exc:
            try:
                if self._pw is not None:
                    self._pw.stop()
            except Exception:
                pass
            self._pw = None
            raise WatchError(f"cannot launch watch browser: {exc}") from exc
        self._page = (
            self._context.pages[0] if self._context.pages
            else self._context.new_page()
        )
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


from .watch_mirror import watch_session  # noqa: E402,F401
