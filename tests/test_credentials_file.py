"""File credential-store fallback + login/status tests."""

from __future__ import annotations

import argparse
import io
import os
import stat
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout

from tests.cred_support import CredentialStoreBase, _login_args, _ns
from skillrack_cli import cli, credentials, session
from skillrack_cli.credentials import keyring_backend as credentials_keyring


class FileFallbackTests(CredentialStoreBase):

    def test_no_keyring_uses_private_file(self) -> None:
        self.keyring_unavailable()
        self.assertTrue(credentials.available())
        backend = credentials.store_password("113224041083@vec", "hunter2")
        self.assertIn("file", backend)
        path = credentials.file_path()
        self.assertTrue(path.exists())
        self.assertEqual(credentials.saved_username(), "113224041083@vec")
        self.assertEqual(credentials.get_password(), "hunter2")
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_file_variants_and_forget(self) -> None:
        self.keyring_unavailable()
        credentials.store_password("113224041083", "secret")
        credentials.remember_username("113224041083@vec")
        self.assertEqual(credentials.get_password(), "secret")
        self.assertTrue(credentials.forget_password())
        self.assertIsNone(credentials.get_password())

    def test_explicit_file_mode_skips_keyring(self) -> None:
        os.environ["SKILLRACK_CREDENTIAL_STORE"] = "file"
        backend = credentials.store_password("roll", "pw")
        self.assertIn("file", backend)
        self.assertEqual(self.fake.store, {})
        self.assertEqual(credentials.get_password("roll"), "pw")

    def test_explicit_keyring_mode_fails_without_keyring(self) -> None:
        os.environ["SKILLRACK_CREDENTIAL_STORE"] = "keyring"
        self.keyring_unavailable()
        self.assertFalse(credentials.available())
        with self.assertRaises(credentials.KeyringUnavailable):
            credentials.store_password("roll", "pw")
        self.assertFalse(credentials.file_path().exists())

    def test_env_password_overrides_reads(self) -> None:
        self.keyring_unavailable()
        credentials.store_password("roll", "stored")
        os.environ["SKILLRACK_PASSWORD"] = "from-env"
        self.assertEqual(credentials.get_password("roll"), "from-env")

    def test_login_without_keyring_stores_file_and_status_reports_it(self) -> None:
        self.keyring_unavailable()
        account = session.Account(
            name="KARTHIKEYAN K", username="113224041083",
            login_id="113224041083@vec",
        )
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(
            session, "authenticate", return_value=account
        ), unittest.mock.patch.object(
            session, "saved_base_url", return_value="https://www.skillrack.com"
        ), unittest.mock.patch("sys.stdin", io.StringIO("hunter2\n")), \
             redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_login(_login_args())
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("file", out.getvalue())
        self.assertEqual(credentials.get_password(), "hunter2")

        status_out = io.StringIO()
        with redirect_stdout(status_out):
            self.assertEqual(cli.cmd_status(_ns()), 0)
        self.assertIn("cred store:  file", status_out.getvalue())


def _login_args():
    import argparse

    return argparse.Namespace(
        user="113224041083@vec", password_stdin=True,
        no_confirm=False, debug=False,
    )


def _ns():
    import argparse

    return argparse.Namespace()


if __name__ == "__main__":
    unittest.main()
