"""Watch page-operation failure handling (fake page, no browser)."""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

import httpx

from skillrack.watch import WatchError
from skillrack.watch.worker import _SyncWatchSession


class _Page:
    def __init__(self, *, goto_result=None, goto_exc=None, evaluate_result=False):
        self.goto_result = goto_result
        self.goto_exc = goto_exc
        self.evaluate_result = evaluate_result

    def goto(self, url, **kwargs):
        if self.goto_exc is not None:
            raise self.goto_exc
        return self.goto_result

    def evaluate(self, script, arg=None):
        return self.evaluate_result

    def wait_for_timeout(self, ms) -> None:
        pass

    def screenshot(self, path) -> None:
        pass


def _watcher(page: _Page) -> _SyncWatchSession:
    watcher = _SyncWatchSession(
        httpx.Client(base_url="https://www.skillrack.com"),
        shot_dir=Path("watch-shots"),
        pause_s=0,
    )
    watcher._page = page
    return watcher


class WatchOpsTests(unittest.TestCase):
    def test_goto_non_ok_response_raises(self) -> None:
        watcher = _watcher(_Page(goto_result=SimpleNamespace(ok=False, status=503)))
        with self.assertRaises(WatchError) as ctx:
            watcher.goto("/faces/ui/login.xhtml", "login")
        self.assertIn("HTTP 503", str(ctx.exception))

    def test_goto_exception_is_wrapped(self) -> None:
        watcher = _watcher(_Page(goto_exc=RuntimeError("boom")))
        with self.assertRaises(WatchError) as ctx:
            watcher.goto("https://www.skillrack.com/", "home")
        self.assertIn("boom", str(ctx.exception))

    def test_missing_click_targets_raise(self) -> None:
        watcher = _watcher(_Page(evaluate_result=False))
        with self.assertRaises(WatchError):
            watcher.click_id("missing")
        with self.assertRaises(WatchError):
            watcher.click_nth("prefix:", ":suffix", 0, "track")
        with self.assertRaises(WatchError):
            watcher.click_level(2)

    def test_fill_captcha_rejects_non_png_source(self) -> None:
        watcher = _watcher(_Page(evaluate_result="http://example.test/captcha.png"))
        with self.assertRaises(WatchError):
            watcher.fill_captcha()

    def test_fill_captcha_rejects_malformed_data_uri(self) -> None:
        watcher = _watcher(_Page(evaluate_result="data:image/png;base64"))
        with self.assertRaises(WatchError) as ctx:
            watcher.fill_captcha()
        self.assertIn("unexpected captcha image source", str(ctx.exception))

    def test_fill_captcha_rejects_invalid_base64(self) -> None:
        watcher = _watcher(_Page(evaluate_result="data:image/png;base64,!!!!"))
        with self.assertRaises(WatchError) as ctx:
            watcher.fill_captcha()
        self.assertIn("decode failed", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
