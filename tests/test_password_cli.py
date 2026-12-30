"""Offline tests for `profile change-password` CLI wiring."""

from __future__ import annotations

import argparse
import io
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace

from skillrack import cli, credentials, session
from skillrack.cli import password_cmds


def _args(ask_password: bool = False, yes: bool = False) -> argparse.Namespace:
    return argparse.Namespace(ask_password=ask_password, yes=yes)


class ChangePasswordCliTests(unittest.TestCase):
    def test_success_changes_password_and_updates_store(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        account = SimpleNamespace(login_id="123456789012@vec")
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", account)
        ), unittest.mock.patch.object(
            password_cmds, "stored_secret", return_value="old-secret"
        ), unittest.mock.patch.object(
            password_cmds.getpass,
            "getpass",
            side_effect=["new-secret", "new-secret"],
        ), unittest.mock.patch.object(
            session,
            "change_password",
            return_value="Password Changed Successfully",
        ) as change, unittest.mock.patch.object(
            password_cmds, "save_session"
        ), unittest.mock.patch.object(
            credentials, "update_password", return_value="file (/tmp/creds, mode 0600)"
        ) as update, redirect_stdout(out), redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 0)
        change.assert_called_once_with("CLIENT", "old-secret", "new-secret")
        update.assert_called_once_with(
            "new-secret", login_id="123456789012@vec"
        )
        self.assertIn("Password Changed Successfully", out.getvalue())
        self.assertIn("stored password updated in file", out.getvalue())
        self.assertEqual(err.getvalue(), "")

    def test_mismatched_new_passwords_do_not_call_site(self) -> None:
        err = io.StringIO()
        account = SimpleNamespace(login_id="123456789012@vec")
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", account)
        ), unittest.mock.patch.object(
            password_cmds, "stored_secret", return_value="old-secret"
        ), unittest.mock.patch.object(
            password_cmds.getpass,
            "getpass",
            side_effect=["new-secret", "different"],
        ), unittest.mock.patch.object(
            session, "change_password"
        ) as change, redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 1)
        change.assert_not_called()
        self.assertIn("passwords do not match", err.getvalue())

    def test_not_logged_in_fails(self) -> None:
        err = io.StringIO()
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", None)
        ), redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 1)
        self.assertIn("not logged in", err.getvalue())

    def test_missing_stored_password_mentions_ask_password(self) -> None:
        err = io.StringIO()
        account = SimpleNamespace(login_id="123456789012@vec")
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", account)
        ), unittest.mock.patch.object(
            password_cmds, "stored_secret", return_value=None
        ), redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 1)
        self.assertIn("--ask-password", err.getvalue())

    def test_site_rejection_reports_message(self) -> None:
        err = io.StringIO()
        account = SimpleNamespace(login_id="123456789012@vec")
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", account)
        ), unittest.mock.patch.object(
            password_cmds, "stored_secret", return_value="old-secret"
        ), unittest.mock.patch.object(
            password_cmds.getpass,
            "getpass",
            side_effect=["new-secret", "new-secret"],
        ), unittest.mock.patch.object(
            session,
            "change_password",
            side_effect=session.PasswordChangeError("the site rejected it"),
        ), unittest.mock.patch.object(
            credentials, "update_password"
        ) as update, redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 1)
        update.assert_not_called()
        self.assertIn("the site rejected it", err.getvalue())

    def test_store_failure_warns_after_site_change(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        account = SimpleNamespace(login_id="123456789012@vec")
        with unittest.mock.patch.object(
            password_cmds, "session_client", return_value=("CLIENT", account)
        ), unittest.mock.patch.object(
            password_cmds, "stored_secret", return_value="old-secret"
        ), unittest.mock.patch.object(
            password_cmds.getpass,
            "getpass",
            side_effect=["new-secret", "new-secret"],
        ), unittest.mock.patch.object(
            session,
            "change_password",
            return_value="Password Changed Successfully",
        ), unittest.mock.patch.object(password_cmds, "save_session"), \
                unittest.mock.patch.object(
                    credentials,
                    "update_password",
                    side_effect=credentials.CredentialStoreError("disk full"),
                ), redirect_stdout(out), redirect_stderr(err):
            code = password_cmds.cmd_profile_change_password(_args(yes=True))
        self.assertEqual(code, 1)
        self.assertIn("Password Changed Successfully", out.getvalue())
        self.assertIn("password changed on the site", err.getvalue())

    def test_parser_wires_subcommand(self) -> None:
        args = cli.build_parser().parse_args(["profile", "change-password"])
        self.assertIs(args.func, password_cmds.cmd_profile_change_password)
        self.assertFalse(args.ask_password)
        self.assertFalse(args.yes)
        args = cli.build_parser().parse_args(
            ["profile", "change-password", "--ask-password"]
        )
        self.assertTrue(args.ask_password)
        args = cli.build_parser().parse_args(
            ["profile", "change-password", "--yes"]
        )
        self.assertTrue(args.yes)

    def test_change_password_requires_yes(self) -> None:
        err = io.StringIO()
        with (
            unittest.mock.patch.object(password_cmds, "session_client") as client,
            redirect_stderr(err),
        ):
            code = password_cmds.cmd_profile_change_password(_args())
        self.assertEqual(code, 2)
        client.assert_not_called()
        self.assertIn("--yes", err.getvalue())


if __name__ == "__main__":
    unittest.main()
