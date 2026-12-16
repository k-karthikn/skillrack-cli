"""ensure_session: expired cookies fall back to re-login and adopt host."""

from __future__ import annotations

import os
import tempfile
import unittest
import unittest.mock

import httpx

from skillrack import session
from skillrack.session import flow as session_flow
from tests.support import make_client


class EnsureSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old = os.environ.get("SKILLRACK_CONFIG_DIR")
        os.environ["SKILLRACK_CONFIG_DIR"] = self._tmp.name

    def tearDown(self) -> None:
        if self._old is None:
            os.environ.pop("SKILLRACK_CONFIG_DIR", None)
        else:
            os.environ["SKILLRACK_CONFIG_DIR"] = self._old
        self._tmp.cleanup()

    def test_expired_cookies_relogin_adopts_saved_host_and_cookie(self) -> None:
        seed = make_client(lambda r: httpx.Response(200))
        seed.cookies.set("JSESSIONID", "old", domain="www.skillrack.com", path="/")
        session.save_cookies(seed, "https://www.skillrack.com")

        client = make_client(
            lambda r: httpx.Response(200, text='<input name="j_password">Login')
        )
        client.cookies.set("JSESSIONID", "stale", domain="www.skillrack.com", path="/")

        account = session.Account(username="123456789012")
        fresh = make_client(lambda r: httpx.Response(200))
        fresh.cookies.set("JSESSIONID", "fresh", domain="skillrack.com", path="/")

        def fake_authenticate(username: str, password: str, debug=None):
            session.save_cookies(fresh, "https://skillrack.com")
            return account

        with unittest.mock.patch.object(
            session_flow, "authenticate", fake_authenticate
        ):
            got = session.ensure_session(client, "123456789012@vec", "secret")

        self.assertIs(got, account)
        self.assertEqual(str(client.base_url).rstrip("/"), "https://skillrack.com")
        self.assertEqual(
            {c.name: c.value for c in client.cookies.jar},
            {"JSESSIONID": "fresh"},
        )

    def test_expired_cookies_without_credentials_returns_none(self) -> None:
        seed = make_client(lambda r: httpx.Response(200))
        seed.cookies.set("JSESSIONID", "old", domain="www.skillrack.com", path="/")
        session.save_cookies(seed)
        client = make_client(
            lambda r: httpx.Response(200, text='<input name="j_password">Login')
        )
        self.assertIsNone(session.ensure_session(client))


if __name__ == "__main__":
    unittest.main()
