"""Cookie persistence tests (temp config dir, mocked transport)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

import httpx

from skillrack import config, session
from tests.support import make_client


class CookieStoreTests(unittest.TestCase):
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

    def test_roundtrip_and_permissions(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        client.cookies.set("JSESSIONID", "abc", domain="www.skillrack.com", path="/")
        session.save_cookies(client)

        mode = Path(config.cookies_path()).stat().st_mode & 0o777
        self.assertEqual(mode, 0o600)

        fresh = make_client(lambda r: httpx.Response(200))
        self.assertEqual(session.load_cookies(fresh), 1)
        self.assertEqual(
            fresh.cookies.get("JSESSIONID", domain="www.skillrack.com"), "abc"
        )

    def test_clear(self) -> None:
        client = make_client(lambda r: httpx.Response(200))
        client.cookies.set("JSESSIONID", "abc", domain="www.skillrack.com")
        session.save_cookies(client)
        self.assertTrue(session.has_saved_cookies())
        self.assertTrue(session.clear_cookies())
        self.assertFalse(session.has_saved_cookies())

    def test_clear_reports_permission_error(self) -> None:
        import unittest.mock

        path = Path(config.cookies_path())
        path.write_text("{}", encoding="utf-8")
        with unittest.mock.patch.object(
            Path, "unlink", side_effect=PermissionError("denied")
        ), self.assertRaises(PermissionError):
            session.clear_cookies()


if __name__ == "__main__":
    unittest.main()
