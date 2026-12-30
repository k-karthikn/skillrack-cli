"""Host-fallback tests for authenticate() (mocked transport)."""

from __future__ import annotations

import unittest
import unittest.mock

import httpx

from skillrack import session
from skillrack.session import flow as session_flow
from tests.support import make_client


class AuthenticateHostTests(unittest.TestCase):
    def test_falls_back_to_apex_when_www_loses_the_session(self) -> None:
        seen: list[str] = []

        def make_factory(base_url: str | None = None) -> httpx.Client:
            host = base_url or session.BASE_URL
            seen.append(host)

            def handler(request: httpx.Request) -> httpx.Response:
                if request.url.path == session.LOGIN_PAGE_PATH:
                    return httpx.Response(200, text="<form action='j_security_check'></form>")
                if request.url.path == session.LOGIN_PATH:
                    return httpx.Response(302, headers={"Location": session.HOME_PATH})
                if "www." in host:
                    return httpx.Response(
                        200, text='<input name="j_password"> Login'
                    )
                return httpx.Response(
                    200, text="<a>Logout</a> TEST USER-123456789012@vec"
                )

            return make_client(handler, base_url=host)

        saved: dict[str, str] = {}

        def fake_save(client, base_url=None) -> None:
            saved["base"] = base_url or ""

        # authenticate() lives in session.flow and resolves new_client /
        # save_cookies in that namespace, so patch there.
        with unittest.mock.patch.object(session_flow, "new_client", make_factory), \
             unittest.mock.patch.object(session_flow, "save_cookies", fake_save):
            account = session.authenticate("123456789012@vec", "secret")

        self.assertEqual(seen, ["https://www.skillrack.com", "https://skillrack.com"])
        self.assertEqual(saved["base"], "https://skillrack.com")
        self.assertEqual(account.username, "123456789012")

    def test_login_post_origin_matches_client_host(self) -> None:
        seen: list[tuple[str | None, str | None]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "POST" and request.url.path == session.LOGIN_PATH:
                seen.append(
                    (
                        request.headers.get("Origin"),
                        request.headers.get("Referer"),
                    )
                )
                return httpx.Response(
                    302, headers={"Location": session.HOME_PATH}
                )
            return httpx.Response(200, text="<html>ok</html>")

        client = make_client(handler, base_url="https://skillrack.com")
        session.login(client, "123456789012@vec", "secret")
        self.assertEqual(
            seen,
            [("https://skillrack.com", f"https://skillrack.com{session.LOGIN_PAGE_PATH}")],
        )

    def test_rejection_does_not_retry_another_host(self) -> None:
        seen: list[str] = []

        def make_factory(base_url: str | None = None):
            host = base_url or session.BASE_URL
            seen.append(host)

            def handler(request: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200, text="Your LoginId and Password combination is Not Valid"
                )

            return make_client(handler, base_url=host)

        with unittest.mock.patch.object(session_flow, "new_client", make_factory), \
             unittest.mock.patch.object(session_flow, "save_cookies", lambda *a, **k: None), \
             self.assertRaises(session.RejectedLogin):
            session.authenticate("123456789012@vec", "wrong")

        self.assertEqual(seen, ["https://www.skillrack.com"])


if __name__ == "__main__":
    unittest.main()
