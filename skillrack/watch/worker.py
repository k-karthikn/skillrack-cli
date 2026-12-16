"""Sync Playwright watch session (worker-thread only; see watch facade)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Self

import httpx

from ..config import config_dir
from . import browser
from .mirror import ensure_logged_in
from .ops import WatchError, WatchOps

logger = logging.getLogger(__name__)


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

    def start(self) -> Self:
        reason = browser.watch_unsupported_reason()
        if reason:
            raise WatchError(reason)
        try:
            from playwright.sync_api import sync_playwright  # optional extra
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
        exe = browser.find_browser()
        if exe:
            kwargs["executable_path"] = exe
        try:
            self._context = self._pw.chromium.launch_persistent_context(
                user_data_dir=str(profile), headless=not self.headed, **kwargs
            )
        except Exception as exc:  # re-raised as WatchError
            try:
                if self._pw is not None:
                    self._pw.stop()
            except Exception as cleanup_exc:  # noqa: BLE001 - keep the original
                logger.debug("watch browser cleanup failed: %s", cleanup_exc)
            self._pw = None
            raise WatchError(f"cannot launch watch browser: {exc}") from exc
        self._page = (
            self._context.pages[0] if self._context.pages
            else self._context.new_page()
        )
        ensure_logged_in(self)
        return self

    def stop(self) -> None:
        try:
            if self._context is not None:
                self._context.close()
            if self._pw is not None:
                self._pw.stop()
        except Exception as exc:  # noqa: BLE001 - teardown is best-effort
            logger.debug("watch browser stop failed: %s", exc)
        self._pw = self._context = self._page = None

    def __enter__(self) -> Self:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()
