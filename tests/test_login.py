"""Offline login tests (mocked transport, no network)."""

from __future__ import annotations

import unittest

import httpx

from skillrack_cli import session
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
                assert "j_username=113224041083" in body
                assert "j_password=" in body
                return httpx.Response(
                    302,
                    headers={
                        "Location": "/faces/ui/profile.xhtml",
                        "Set-Cookie": "JSESSIONID=abc; Path=/; Domain=www.skillrack.com",
                    },
                )
            return httpx.Response(
                200, text="<a>Logout</a> KARTHIKEYAN K-113224041083@vec"
            )

        session.login(make_client(handler), "113224041083", "secret")
        self.assertEqual(seen[:2], [session.LOGIN_PAGE_PATH, session.LOGIN_PATH])

    def test_invalid_credentials_raise(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200, text="Your LoginId and Password combination is Not Valid"
            )

        with self.assertRaises(session.AuthError):
            session.login(make_client(handler), "113224041083", "wrong")

    def test_missing_fields_rejected(self) -> None:
        with self.assertRaises(session.AuthError):
            session.login(make_client(lambda r: httpx.Response(200)), "", "")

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
        text = "<div>KARTHIKEYAN K-113224041083@vec</div><a>Logout</a>"
        client = make_client(lambda r: httpx.Response(200, text=text))
        account = session.identify(client)
        assert account is not None
        self.assertEqual(account.username, "113224041083")
        self.assertEqual(account.name, "KARTHIKEYAN K")
        self.assertEqual(account.login_id, "113224041083@vec")


if __name__ == "__main__":
    unittest.main()
