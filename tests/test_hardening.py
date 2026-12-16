"""Hardening/edge-case tests: retries, watch failures, EOF handling."""

from __future__ import annotations

import unittest
import unittest.mock

import httpx

from skillrack.cli import interactive
from skillrack.cli.watch_mirror_cmds import mirror_after
from skillrack.problems import nav
from skillrack.watch import BrowserWatch, watch_session
from tests.support import make_client


class GetRetryTests(unittest.TestCase):
    def test_transient_failure_then_success(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] < 3:
                raise httpx.ConnectTimeout("boom")
            return httpx.Response(200, text="<a>Logout</a> ok")

        with unittest.mock.patch.object(nav.time, "sleep", lambda _s: None):
            text = nav.get_html(make_client(handler), "/x", "probe")
        self.assertIn("ok", text)
        self.assertEqual(calls["n"], 3)

    def test_http_error_not_retried(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(500, text="err")

        with unittest.mock.patch.object(nav.time, "sleep", lambda _s: None), \
                self.assertRaises(nav.ProblemsError):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 1)

    def test_retryable_status_then_success(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] < 3:
                return httpx.Response(503, text="busy")
            return httpx.Response(200, text="<a>Logout</a> ok")

        with unittest.mock.patch.object(nav.time, "sleep", lambda _s: None):
            text = nav.get_html(make_client(handler), "/x", "probe")
        self.assertIn("ok", text)
        self.assertEqual(calls["n"], 3)

    def test_persistent_retryable_status_raises_after_3(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(503, text="busy")

        with unittest.mock.patch.object(nav.time, "sleep", lambda _s: None), \
                self.assertRaises(nav.ProblemsError):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 3)

    def test_persistent_timeout_raises_after_3(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            raise httpx.ReadTimeout("slow")

        with unittest.mock.patch.object(nav.time, "sleep", lambda _s: None), \
                self.assertRaises(httpx.TimeoutException):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 3)


class WatchFailureTests(unittest.TestCase):
    def test_disabled_yields_none(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        with watch_session(client, enabled=False) as watcher:
            self.assertIsNone(watcher)

    def test_start_failure_yields_none_not_raise(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        with unittest.mock.patch.object(
            BrowserWatch, "start", side_effect=RuntimeError("no browser")
        ), watch_session(client, enabled=True) as watcher:
            self.assertIsNone(watcher)

    def test_mirror_after_none_watcher_is_noop(self) -> None:
        # Must not touch the network/client at all.
        mirror_after(
            None, level=2, category=0, track=0, set_index=0,
            problem_index=0, program_id=999999, editor=True,
        )


class InteractiveEofTests(unittest.TestCase):
    def test_eof_exits_130(self) -> None:
        class EofPrompter:
            def fuzzy(self, message, choices):
                raise EOFError

            def select(self, message, choices):
                raise EOFError

            def text(self, message):
                raise EOFError

            def confirm(self, message):
                raise EOFError

        code = interactive.run_interactive(object(), EofPrompter())
        self.assertEqual(code, 130)


if __name__ == "__main__":
    unittest.main()
