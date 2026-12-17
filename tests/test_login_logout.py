"""Logout/login identity tests: logout forgets the login id too."""

from __future__ import annotations

import argparse
import io
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout

from skillrack import cli, credentials, session
from skillrack.config import config_dir
from tests.cred_support import CredentialStoreBase, _ns


class LogoutIdentityTests(CredentialStoreBase):

    def test_forget_username_removes_identity(self) -> None:
        self.keyring_unavailable()
        credentials.store_password("123456789012@vec", "hunter2")
        self.assertEqual(credentials.saved_username(), "123456789012@vec")
        self.assertTrue(credentials.forget_username())
        self.assertIsNone(credentials.saved_username())
        self.assertFalse(credentials.forget_username())

    def test_logout_forgets_password_session_login_id_and_watch_profile(self) -> None:
        self.keyring_unavailable()
        credentials.store_password("123456789012@vec", "hunter2")
        profile = config_dir() / "watch-profile"
        (profile / "Default").mkdir(parents=True)
        (profile / "Default" / "Cookies").write_bytes(b"x")
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.cmd_logout(_ns())
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("removed stored password", text)
        self.assertIn("removed stored login id", text)
        self.assertIn("removed watch browser profile", text)
        self.assertIsNone(credentials.saved_username())
        self.assertIsNone(credentials.get_password())
        self.assertFalse(profile.exists())

    def test_login_eof_on_id_reports_cleanly(self) -> None:
        self.keyring_unavailable()
        args = argparse.Namespace(user=None, password_stdin=True,
                                  no_confirm=True, debug=False)
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch(
            "builtins.input", side_effect=EOFError
        ), redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_login(args)
        self.assertEqual(code, 2)
        self.assertIn("could not read login id", err.getvalue())

    def test_login_remember_username_oserror_reports_cleanly(self) -> None:
        self.keyring_unavailable()
        account = session.Account(
            name="K", username="123456789012",
            login_id="123456789012@vec")
        args = argparse.Namespace(user="123456789012@vec",
                                  password_stdin=True,
                                  no_confirm=True, debug=False)
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(
                session, "authenticate", return_value=account), \
                unittest.mock.patch(
                    "skillrack.credentials.store.remember_username",
                    side_effect=OSError("read-only")), \
                unittest.mock.patch("sys.stdin", io.StringIO("hunter2\n")), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_login(args)
        self.assertEqual(code, 1)
        self.assertIn("login details were not saved", err.getvalue())

    def test_login_with_stale_id_and_no_password_asks_for_id_again(self) -> None:
        # Regression: an older logout removed the password but left the login
        # id behind, so login asked for the password only. A remembered id
        # with no stored password behind it must be forgotten and re-asked.
        self.keyring_unavailable()
        credentials.remember_username("111111111111@vec")
        account = session.Account(
            name="K", username="999999999999", login_id="999999999999@vec")
        args = argparse.Namespace(user=None, password_stdin=True,
                                  no_confirm=True, debug=False)
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(
                session, "authenticate", return_value=account) as auth, \
                unittest.mock.patch.object(
                    session, "saved_base_url",
                    return_value="https://www.skillrack.com"), \
                unittest.mock.patch("builtins.input",
                                    return_value="999999999999@vec") as ask_id, \
                unittest.mock.patch("sys.stdin", io.StringIO("hunter2\n")), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_login(args)
        self.assertEqual(code, 0, err.getvalue())
        ask_id.assert_called()
        self.assertEqual(auth.call_args.args[0], "999999999999@vec")
        self.assertEqual(credentials.saved_username(), "999999999999@vec")

    def test_login_with_known_id_and_password_still_skips_id_prompt(self) -> None:
        self.keyring_unavailable()
        credentials.store_password("123456789012@vec", "oldpw")
        account = session.Account(
            name="K", username="123456789012", login_id="123456789012@vec")
        args = argparse.Namespace(user=None, password_stdin=True,
                                  no_confirm=True, debug=False)
        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(
                session, "authenticate", return_value=account) as auth, \
                unittest.mock.patch.object(
                    session, "saved_base_url",
                    return_value="https://www.skillrack.com"), \
                unittest.mock.patch("builtins.input",
                                    side_effect=AssertionError("id is known")), \
                unittest.mock.patch("sys.stdin", io.StringIO("newpw\n")), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_login(args)
        self.assertEqual(code, 0, err.getvalue())
        self.assertEqual(auth.call_args.args[0], "123456789012@vec")


if __name__ == "__main__":
    unittest.main()
