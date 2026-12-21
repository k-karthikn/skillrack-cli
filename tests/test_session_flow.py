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

    def test_valid_cookies_check_identity_in_one_request(self) -> None:
        seed = make_client(lambda r: httpx.Response(200))
        seed.cookies.set("JSESSIONID", "live", domain="www.skillrack.com", path="/")
        session.save_cookies(seed, "https://www.skillrack.com")
        hits: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            hits.append(request)
            return httpx.Response(
                200, text="<a>Logout</a> TEST USER-123456789012@vec"
            )

        account = session.ensure_session(make_client(handler))
        assert account is not None
        self.assertEqual(account.login_id, "123456789012@vec")
        self.assertEqual(len(hits), 1)


class CloneFactoryTests(unittest.TestCase):
    def test_clone_copies_cookies_and_keeps_template_isolated(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text="Logout")

        template = make_client(handler)
        template.cookies.set(
            "JSESSIONID", "live", domain="www.skillrack.com", path="/"
        )
        factory = session.clone_factory(template)
        first, second = factory(), factory()
        try:
            self.assertEqual(
                [(c.name, c.value) for c in first.cookies.jar],
                [(c.name, c.value) for c in second.cookies.jar],
            )
            self.assertEqual(str(first.base_url).rstrip("/"), "https://www.skillrack.com")
            first.cookies.set(
                "extra", "1", domain="www.skillrack.com", path="/"
            )
            self.assertNotIn(
                "extra", {c.name for c in template.cookies.jar}
            )
            self.assertNotIn(
                "extra", {c.name for c in second.cookies.jar}
            )
            response = first.get("/faces/ui/profile.xhtml")
            self.assertEqual(response.status_code, 200)
        finally:
            first.close()
            second.close()

    def test_real_transport_is_per_clone(self) -> None:
        template = session.new_client()
        clones = session.clone_factory(template)
        first, second = clones(), clones()
        try:
            self.assertIsNot(first._transport, template._transport)
            self.assertIsNot(first._transport, second._transport)
        finally:
            first.close()
            second.close()
            template.close()


if __name__ == "__main__":
    unittest.main()
