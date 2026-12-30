"""Hardening/edge-case tests: retries, watch failures, EOF handling."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from contextlib import redirect_stderr

import httpx

from skillrack import cli, session
from skillrack import nav as shared_nav
from skillrack.cli import context, interactive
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

        with unittest.mock.patch.object(shared_nav.time, "sleep", lambda _s: None):
            text = nav.get_html(make_client(handler), "/x", "probe")
        self.assertIn("ok", text)
        self.assertEqual(calls["n"], 3)

    def test_http_error_not_retried(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(500, text="err")

        with (
            unittest.mock.patch.object(shared_nav.time, "sleep", lambda _s: None),
            self.assertRaises(nav.ProblemsError),
        ):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 1)

    def test_retryable_status_then_success(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] < 3:
                return httpx.Response(503, text="busy")
            return httpx.Response(200, text="<a>Logout</a> ok")

        with unittest.mock.patch.object(shared_nav.time, "sleep", lambda _s: None):
            text = nav.get_html(make_client(handler), "/x", "probe")
        self.assertIn("ok", text)
        self.assertEqual(calls["n"], 3)

    def test_persistent_retryable_status_raises_after_3(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(503, text="busy")

        with (
            unittest.mock.patch.object(shared_nav.time, "sleep", lambda _s: None),
            self.assertRaises(nav.ProblemsError),
        ):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 3)

    def test_persistent_timeout_raises_after_3(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            raise httpx.ReadTimeout("slow")

        with (
            unittest.mock.patch.object(shared_nav.time, "sleep", lambda _s: None),
            self.assertRaises(httpx.TimeoutException),
        ):
            nav.get_html(make_client(handler), "/x", "probe")
        self.assertEqual(calls["n"], 3)


class WatchFailureTests(unittest.TestCase):
    def test_disabled_yields_none(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        with watch_session(client, enabled=False) as watcher:
            self.assertIsNone(watcher)

    def test_start_failure_yields_none_not_raise(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        with (
            unittest.mock.patch.object(
                BrowserWatch, "start", side_effect=RuntimeError("no browser")
            ),
            watch_session(client, enabled=True) as watcher,
        ):
            self.assertIsNone(watcher)

    def test_mirror_after_none_watcher_is_noop(self) -> None:
        # Must not touch the network/client at all.
        mirror_after(
            None,
            level=2,
            category=0,
            track=0,
            set_index=0,
            problem_index=0,
            program_id=999999,
            editor=True,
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


class GuardedErrorTests(unittest.TestCase):
    def test_guarded_maps_session_auth_error(self) -> None:
        err = io.StringIO()
        with (
            unittest.mock.patch.object(
                context,
                "require_client",
                side_effect=session.AuthError("expired"),
            ),
            redirect_stderr(err),
        ):
            result, code = context.guarded(lambda c: 42)
        self.assertIsNone(result)
        self.assertEqual(code, 1)
        self.assertIn("expired", err.getvalue())

    def test_guarded_warns_when_cookie_save_fails(self) -> None:
        err = io.StringIO()
        with (
            unittest.mock.patch.object(
                context, "require_client", return_value=object()
            ),
            unittest.mock.patch.object(
                session, "save_cookies", side_effect=OSError("read-only")
            ),
            redirect_stderr(err),
        ):
            result, code = context.guarded(lambda c: 42)
        self.assertEqual((result, code), (42, 0))
        self.assertIn("warning", err.getvalue())

    def test_main_catches_auth_error_from_command(self) -> None:
        err = io.StringIO()
        with (
            unittest.mock.patch.object(
                context,
                "require_client",
                side_effect=session.AuthError("bad credentials"),
            ),
            redirect_stderr(err),
        ):
            code = cli.main(["problems", "levels"])
        self.assertEqual(code, 1)
        self.assertIn("bad credentials", err.getvalue())


if __name__ == "__main__":
    unittest.main()
