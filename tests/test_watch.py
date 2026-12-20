"""Watch mirror tests: cookie conversion + fake-page replay sequence."""

from __future__ import annotations

import io
import queue
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr
from pathlib import Path

import httpx

from skillrack.watch import BrowserWatch, WatchError, watch_session
from skillrack.watch import browser as watch_browser
from skillrack.watch import calls as watch_calls
from skillrack.watch import facade as watch_facade
from skillrack.watch import worker as watch_worker
from skillrack.watch.captcha import playwright_cookies
from skillrack.watch.worker import _SyncWatchSession
from tests.support import make_client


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

    def evaluate(self, script, arg=None):
        self.calls.append(("evaluate", str(script), arg))
        return True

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



class WatchFacadeTests(unittest.TestCase):
    def _watch(self) -> BrowserWatch:
        return BrowserWatch(make_client(lambda r: httpx.Response(200)))

    def test_call_before_start_raises(self) -> None:
        with self.assertRaises(WatchError) as ctx:
            self._watch().screenshot("x")
        self.assertIn("not started", str(ctx.exception))

    def test_call_timeout_raises_watch_error(self) -> None:
        watch = self._watch()
        watch._thread = object()
        with unittest.mock.patch.object(watch_calls, "CALL_TIMEOUT_S", 0.01), \
                self.assertRaises(WatchError) as ctx:
            watch.screenshot("editor")
        self.assertIn("timed out", str(ctx.exception))

    def test_stop_logs_when_worker_stays_alive(self) -> None:
        class _AliveThread:
            def join(self, timeout=None) -> None:
                self.timeout = timeout

            def is_alive(self) -> bool:
                return True

        watch = self._watch()
        alive = _AliveThread()
        watch._thread = alive
        with unittest.mock.patch.object(watch_facade, "STOP_TIMEOUT_S", 0.01), \
                self.assertLogs(watch_facade.logger, level="WARNING") as logs:
            watch.stop()
        self.assertIn("did not stop", "\n".join(logs.output))
        self.assertIs(watch._thread, alive)

    def test_timed_out_queued_call_is_skipped_by_worker(self) -> None:
        watch = self._watch()
        watch._thread = object()
        with unittest.mock.patch.object(watch_calls, "CALL_TIMEOUT_S", 0.01), \
                self.assertRaises(WatchError):
            watch.screenshot("editor")
        item = watch._queue.get_nowait()
        self.assertTrue(item.cancelled)

    def test_start_failure_leaves_facade_callable(self) -> None:
        watch = self._watch()

        def failing_worker(ready: queue.Queue) -> None:
            ready.put(RuntimeError("no browser"))

        with unittest.mock.patch.object(watch, "_worker_main", failing_worker), \
                self.assertRaises(RuntimeError):
            watch.start()
        self.assertIsNone(watch._thread)
        with self.assertRaises(WatchError) as ctx:
            watch.screenshot("x")
        self.assertIn("not started", str(ctx.exception))

    def test_start_twice_raises(self) -> None:
        class _AliveThread:
            def is_alive(self) -> bool:
                return True

        watch = self._watch()
        watch._thread = _AliveThread()
        with self.assertRaises(WatchError) as ctx:
            watch.start()
        self.assertIn("already started", str(ctx.exception))

    def test_worker_start_failure_cleans_up_session(self) -> None:
        class _FailingSession:
            def __init__(self) -> None:
                self.stopped = False

            def start(self) -> None:
                raise RuntimeError("no browser")

            def stop(self) -> None:
                self.stopped = True

        session = _FailingSession()
        watch = self._watch()
        ready: queue.Queue = queue.Queue()
        with unittest.mock.patch.object(
            watch_worker, "_SyncWatchSession", lambda *a, **k: session
        ):
            watch._worker_main(ready)
        outcome = ready.get_nowait()
        self.assertIsInstance(outcome, RuntimeError)
        self.assertTrue(session.stopped)


class WatchPlatformTests(unittest.TestCase):
    def test_android_raises_clear_watch_error(self) -> None:
        watch = _SyncWatchSession(httpx.Client(base_url="https://www.skillrack.com"))
        with unittest.mock.patch.object(
            watch_browser, "watch_unsupported_reason",
            return_value="watch browser mirror is not supported on Android/Termux",
        ), self.assertRaises(WatchError) as ctx:
            watch.start()
        self.assertIn("Termux", str(ctx.exception))

    def test_unsupported_watch_is_warning_noop(self) -> None:
        err = io.StringIO()
        client = httpx.Client(base_url="https://www.skillrack.com")
        with unittest.mock.patch.object(
            watch_browser, "watch_unsupported_reason",
            return_value="not supported on Android/Termux",
        ), redirect_stderr(err), watch_session(client, enabled=True) as watcher:
            self.assertIsNone(watcher)
        self.assertIn("watch unavailable", err.getvalue())



if __name__ == "__main__":
    unittest.main()
