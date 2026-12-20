"""Playwright page operations shared by the watch session (worker thread)."""

from __future__ import annotations

import logging
from pathlib import Path

from .scripts import (
    CLICK_ID_JS,
    CLICK_LEVEL_JS,
    CLICK_NTH_JS,
    PAGE_LOAD_TIMEOUT_MS,
    SHOW_BLANKS_JS,
    SHOW_CODE_JS,
)

logger = logging.getLogger(__name__)


class WatchError(RuntimeError):
    pass


class WatchOps:
    shot_dir: Path
    pause_s: float
    _page: object
    _client: object
    _seq: int

    def _pause(self) -> None:
        self._page.wait_for_timeout(int(self.pause_s * 1000))

    def screenshot(self, label: str) -> None:
        if self._page is None:
            return
        try:
            self.shot_dir.mkdir(parents=True, exist_ok=True)
            self._seq += 1
            target = self.shot_dir / f"{self._seq:02d}-{label}.png"
            self._page.screenshot(path=str(target))
        except Exception as exc:  # noqa: BLE001 - screenshots are diagnostics
            logger.debug("watch screenshot failed: %s", exc)

    def _require_page(self):
        if self._page is None:
            raise WatchError("watch browser not started")
        return self._page

    def goto(self, url: str, label: str = "page") -> None:
        self._require_page()
        if url.startswith("/"):
            url = str(self._client.base_url).rstrip("/") + url
        try:
            response = self._page.goto(
                url, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT_MS
            )
        except Exception as exc:
            raise WatchError(f"watch navigation failed: {url}: {exc}") from exc
        if response is not None and not response.ok:
            raise WatchError(
                f"watch navigation returned HTTP {response.status} for {url}"
            )
        self._pause()
        self.screenshot(label)

    def _after_click(self, clicked, message: str, label: str) -> None:
        if not clicked:
            raise WatchError(message)
        self._pause()
        self.screenshot(label)

    def click_id(self, element_id: str, label: str = "click") -> None:
        clicked = self._require_page().evaluate(CLICK_ID_JS, element_id)
        self._after_click(clicked, f"watch click target not found: #{element_id}", label)

    def click_nth(self, prefix: str, suffix: str, index: int, label: str) -> None:
        clicked = self._require_page().evaluate(
            CLICK_NTH_JS, [prefix, suffix, index]
        )
        self._after_click(
            clicked,
            f"watch click target not found: {prefix}*{suffix}[{index}]",
            label,
        )

    def click_level(self, level: int, label: str = "level") -> None:
        clicked = self._require_page().evaluate(CLICK_LEVEL_JS, level)
        self._after_click(clicked, f"watch level link not found: {level}", label)

    def fill_captcha(self) -> None:
        # Local import: mirror imports ops at module level.
        from .captcha import fill_captcha as _fill

        _fill(self)

    def show_code(self, code: str) -> None:
        """Display submitted source in the mirrors editor (Ace + textarea)."""
        if self._page is None:
            return
        self._page.evaluate(SHOW_CODE_JS, code)
        self._pause()
        self.screenshot("submitted")

    def show_blanks(self, values) -> None:
        """Display submitted multifib answers in the mirror's blank inputs."""
        if self._page is None:
            return
        self._page.evaluate(SHOW_BLANKS_JS, list(values))
        self._pause()
        self.screenshot("submitted")

    def mirror_to_gate(self, **kwargs) -> None:
        # Local import: mirror imports ops at module level.
        from .mirror import mirror_to_gate as _m

        _m(self, **kwargs)

    def mirror_to_editor(self, **kwargs) -> None:
        # Local import: mirror imports ops at module level.
        from .mirror import mirror_to_editor as _m

        _m(self, **kwargs)
