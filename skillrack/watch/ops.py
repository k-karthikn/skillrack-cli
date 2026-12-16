"""Playwright page operations shared by the watch session (worker thread)."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

PAGE_LOAD_TIMEOUT_MS = 60_000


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

    def goto(self, url: str, label: str = "page") -> None:
        if self._page is None:
            raise WatchError("watch browser not started")
        if url.startswith("/"):
            url = str(self._client.base_url).rstrip("/") + url
        self._page.goto(url, wait_until="domcontentloaded",
                        timeout=PAGE_LOAD_TIMEOUT_MS)
        self._pause()
        self.screenshot(label)

    def click_id(self, element_id: str, label: str = "click") -> None:
        self._page.evaluate(
            "(id) => document.getElementById(id)?.click()", element_id
        )
        self._pause()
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
        self._pause()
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
        self._pause()
        self.screenshot(label)

    def fill_captcha(self) -> None:
        # Local import: mirror imports ops at module level.
        from .mirror import fill_captcha as _fill

        _fill(self)

    def show_code(self, code: str) -> None:
        """Display submitted source in the mirrors editor (Ace + textarea)."""
        if self._page is None:
            return
        self._page.evaluate(
            """(c) => {
              const t = document.querySelector('textarea[name=txtCode]');
              if (t) t.value = c;
              if (window.ace) for (const id of ['ctracktxtCode', 'ctutortxtCode']) {
                try { ace.edit(id).setValue(c, -1); } catch (e) {}
              }
            }""",
            code,
        )
        self._pause()
        self.screenshot("submitted")

    def show_blanks(self, values) -> None:
        """Display submitted multifib answers in the mirror's blank inputs."""
        if self._page is None:
            return
        self._page.evaluate(
            """(vals) => {
              const inputs = document.querySelectorAll(
                '#multifibpanel input[type=text]');
              vals.forEach((v, i) => { if (inputs[i]) inputs[i].value = v; });
            }""",
            list(values),
        )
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
