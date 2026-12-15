"""Watch mirror tests: cookie conversion + fake-page replay sequence."""

from __future__ import annotations

import io
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr
from pathlib import Path

import httpx

from skillrack_cli.watch import browser as watch_browser
from skillrack_cli.watch import WatchError, watch_session
from skillrack_cli.watch.mirror import playwright_cookies
from skillrack_cli.watch.worker import _SyncWatchSession


class CookieConversionTests(unittest.TestCase):
    def test_conversion(self) -> None:
        client = httpx.Client(base_url="https://www.skillrack.com")
        client.cookies.set("JSESSIONID", "abc", domain="www.skillrack.com", path="/")
        jar = httpx.Cookies({"AWSALB": "xyz", "JSESSIONID": "abc"})
        cookies = playwright_cookies(jar.jar)
        by_name = {c["name"]: c for c in cookies}
        self.assertEqual(by_name["JSESSIONID"]["value"], "abc")
        self.assertIn("secure", by_name["AWSALB"])
        self.assertNotIn("expires", by_name["JSESSIONID"])


class _FakePage:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def goto(self, url, **kwargs) -> None:
        self.calls.append(("goto", url))

    def evaluate(self, script, arg=None) -> None:
        self.calls.append(("evaluate", str(script)[:60], arg))

    def wait_for_timeout(self, ms) -> None:
        self.calls.append(("wait", ms))

    def screenshot(self, path) -> None:
        self.calls.append(("shot", Path(path).name))


class MirrorSequenceTests(unittest.TestCase):
    def test_gate_mirror_records_clicks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            watcher = _SyncWatchSession(
                httpx.Client(base_url="https://www.skillrack.com"),
                shot_dir=Path(tmp) / "shots",
            )
            watcher._page = _FakePage()
            watcher.mirror_to_gate(
                level=2, category=0, track=0, set_index=0,
                final_button_id="pctbl:0:j_id_5w",
            )
            kinds = [c[0] for c in watcher._page.calls]
            self.assertEqual(kinds[0], "goto")
            shots = [c[1] for c in watcher._page.calls if c[0] == "shot"]
            self.assertGreaterEqual(len(shots), 5)
            self.assertTrue(any("problem" in s for s in shots))



class WatchPlatformTests(unittest.TestCase):
    def test_android_raises_clear_watch_error(self) -> None:
        watch = _SyncWatchSession(httpx.Client(base_url="https://www.skillrack.com"))
        with unittest.mock.patch.object(
            watch_browser, "watch_unsupported_reason",
            return_value="watch browser mirror is not supported on Android/Termux",
        ):
            with self.assertRaises(WatchError) as ctx:
                watch.start()
        self.assertIn("Termux", str(ctx.exception))

    def test_unsupported_watch_is_warning_noop(self) -> None:
        err = io.StringIO()
        client = httpx.Client(base_url="https://www.skillrack.com")
        with unittest.mock.patch.object(
            watch_browser, "watch_unsupported_reason",
            return_value="not supported on Android/Termux",
        ), redirect_stderr(err):
            with watch_session(client, enabled=True) as watcher:
                self.assertIsNone(watcher)
        self.assertIn("watch unavailable", err.getvalue())


if __name__ == "__main__":
    unittest.main()
