"""Offline login tests (mocked transport, no network)."""

from __future__ import annotations

import unittest

import httpx

from skillrack import session
from tests.support import make_client


class LoginTests(unittest.TestCase):
    def test_success_redirect_then_home(self) -> None:
        seen: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request.url.path)
            if request.url.path == session.LOGIN_PAGE_PATH:
                return httpx.Response(200, text='<form action="j_security_check"></form>')
            if request.url.path == session.LOGIN_PATH:
                body = request.read().decode()
                assert "j_username=123456789012" in body
                assert "j_password=" in body
                return httpx.Response(
                    302,
                    headers={
                        "Location": "/faces/ui/profile.xhtml",
                        "Set-Cookie": "JSESSIONID=abc; Path=/; Domain=www.skillrack.com",
                    },
                )
            return httpx.Response(
                200, text="<a>Logout</a> TEST USER-123456789012@vec"
            )

        session.login(make_client(handler), "123456789012", "secret")
        self.assertEqual(seen[:2], [session.LOGIN_PAGE_PATH, session.LOGIN_PATH])

    def test_invalid_credentials_raise(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200, text="Your LoginId and Password combination is Not Valid"
            )

        with self.assertRaises(session.AuthError):
            session.login(make_client(handler), "123456789012", "wrong")

    def test_missing_fields_rejected(self) -> None:
        with self.assertRaises(session.AuthError):
            session.login(make_client(lambda r: httpx.Response(200)), "", "")

    def test_login_get_transport_error_wrapped(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("offline", request=request)

        with self.assertRaises(session.AuthError) as ctx:
            session.login(make_client(handler), "123456789012", "secret")
        self.assertIn("cannot reach the login page", str(ctx.exception))

    def test_login_post_transport_error_wrapped(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == session.LOGIN_PAGE_PATH:
                return httpx.Response(200, text="<form></form>")
            raise httpx.ReadTimeout("slow", request=request)

        with self.assertRaises(session.AuthError) as ctx:
            session.login(make_client(handler), "123456789012", "secret")
        self.assertIn("login request failed", str(ctx.exception))

    def test_login_redirect_transport_error_wrapped(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == session.LOGIN_PAGE_PATH:
                return httpx.Response(200, text="<form></form>")
            if request.url.path == session.LOGIN_PATH:
                return httpx.Response(
                    302, headers={"Location": "/faces/ui/profile.xhtml"}
                )
            raise httpx.ConnectError("offline", request=request)

        with self.assertRaises(session.AuthError) as ctx:
            session.login(make_client(handler), "123456789012", "secret")
        self.assertIn("login redirect failed", str(ctx.exception))

    def test_login_500_raises_auth_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == session.LOGIN_PAGE_PATH:
                return httpx.Response(200, text="<form></form>")
            return httpx.Response(500, text="server error")

        with self.assertRaises(session.AuthError) as ctx:
            session.login(make_client(handler), "123456789012", "secret")
        self.assertIn("HTTP 500", str(ctx.exception))

    def test_is_authenticated(self) -> None:
        ok = make_client(lambda r: httpx.Response(200, text="<nav>Logout</nav>"))
        self.assertTrue(session.is_authenticated(ok))

        gated = make_client(
            lambda r: httpx.Response(
                200, text='<input name="j_password" placeholder="Password">Login'
            )
        )
        self.assertFalse(session.is_authenticated(gated))

    def test_identify_parses_header(self) -> None:
        text = "<div>TEST USER-123456789012@vec</div><a>Logout</a>"
        client = make_client(lambda r: httpx.Response(200, text=text))
        account = session.identify(client)
        assert account is not None
        self.assertEqual(account.username, "123456789012")
        self.assertEqual(account.name, "TEST USER")
        self.assertEqual(account.login_id, "123456789012@vec")

    def test_probe_session_is_one_request(self) -> None:
        hits: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            hits.append(request)
            return httpx.Response(
                200, text="<a>Logout</a> TEST USER-123456789012@vec"
            )

        ok, account = session.probe_session(make_client(handler))
        self.assertTrue(ok)
        assert account is not None
        self.assertEqual(account.login_id, "123456789012@vec")
        self.assertEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
