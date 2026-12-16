"""Offline tests: one profile fetch + render path for CLI/interactive/lib."""

from __future__ import annotations

import argparse
import io
import unittest
import unittest.mock
from contextlib import redirect_stdout
from types import SimpleNamespace

from skillrack import session
from skillrack.cli import account_cmds, interactive_lists, ui


class LoadProfileTests(unittest.TestCase):

    def test_load_profile_unlocks_once_then_parses_and_fetches(self) -> None:
        info = SimpleNamespace(profile_url="/profile/1/key")
        with unittest.mock.patch(
                "skillrack.session.profile.unlock_profile",
                return_value="<html>unlocked</html>") as unlock, \
                unittest.mock.patch(
                    "skillrack.session.profile_parse.parse_profile",
                    return_value=info) as parse, \
                unittest.mock.patch(
                    "skillrack.session.profile.fetch_resume",
                    return_value="RESUME") as fetch:
            got_info, resume = session.load_profile("CLIENT", "pw")
        self.assertIs(got_info, info)
        self.assertEqual(resume, "RESUME")
        unlock.assert_called_once_with("CLIENT", "pw")
        parse.assert_called_once_with("<html>unlocked</html>")
        fetch.assert_called_once_with("CLIENT", "/profile/1/key")

    def test_profile_info_from_already_unlocked_html(self) -> None:
        info = SimpleNamespace(profile_url="/profile/2/key")
        with unittest.mock.patch(
                "skillrack.session.profile_parse.parse_profile",
                return_value=info), \
                unittest.mock.patch(
                    "skillrack.session.profile.fetch_resume",
                    return_value=None) as fetch:
            got, _resume = session.profile_info("CLIENT", "<html/>")
        self.assertIs(got, info)
        fetch.assert_called_once_with("CLIENT", "/profile/2/key")


class RendererTests(unittest.TestCase):

    def test_piped_output_is_exact_plain_text_unwrapped(self) -> None:
        text = "Label: " + "x" * 120 + "\nNoColonLine"
        out = io.StringIO()
        with redirect_stdout(out):
            ui.print_profile_text(text)
        self.assertEqual(out.getvalue(), text + "\n")


def profile_args(raw: bool) -> argparse.Namespace:
    return argparse.Namespace(raw=raw, ask_password=False)


class CliProfileShowTests(unittest.TestCase):

    def run_show(self, raw: bool):
        info, resume = SimpleNamespace(), SimpleNamespace()
        out = io.StringIO()
        with unittest.mock.patch.object(
                account_cmds, "session_client",
                return_value=("CLIENT", SimpleNamespace())), \
                unittest.mock.patch.object(
                    account_cmds, "stored_secret", return_value="pw"), \
                unittest.mock.patch.object(
                    session, "unlock_profile",
                    return_value="<html>raw-page</html>") as unlock, \
                unittest.mock.patch.object(session, "save_cookies"), \
                unittest.mock.patch.object(
                    session, "profile_info",
                    return_value=(info, resume)) as pinfo, \
                unittest.mock.patch.object(
                    session, "format_profile",
                    return_value="Name: TEST USER\nScore: 42"), \
                unittest.mock.patch.object(ui, "is_terminal",
                                           return_value=False), \
                redirect_stdout(out):
            code = account_cmds.cmd_profile_show(profile_args(raw))
        return code, out.getvalue(), unlock, pinfo

    def test_shows_formatted_profile_like_interactive(self) -> None:
        code, text, unlock, pinfo = self.run_show(raw=False)
        self.assertEqual(code, 0)
        self.assertEqual(text, "Name: TEST USER\nScore: 42\n")
        unlock.assert_called_once_with("CLIENT", "pw")
        pinfo.assert_called_once_with("CLIENT", "<html>raw-page</html>")

    def test_raw_still_prints_full_html(self) -> None:
        code, text, _unlock, pinfo = self.run_show(raw=True)
        self.assertEqual(code, 0)
        self.assertEqual(text, "<html>raw-page</html>\n")
        pinfo.assert_not_called()


class InteractiveProfileTests(unittest.TestCase):

    def test_profile_menu_uses_load_profile_and_shared_renderer(self) -> None:
        client = object()
        out = io.StringIO()
        with unittest.mock.patch.object(
                interactive_lists.credentials, "get_password", return_value="pw"), \
                unittest.mock.patch.object(
                    session, "load_profile",
                    return_value=(SimpleNamespace(), SimpleNamespace())) as load, \
                unittest.mock.patch.object(
                    session, "format_profile",
                    return_value="Name: TEST USER"), \
                unittest.mock.patch.object(session, "save_cookies"), \
                redirect_stdout(out):
            shown = interactive_lists._profile_menu(client, prompter=None)
        self.assertTrue(shown)
        self.assertIn("Name: TEST USER", out.getvalue())
        load.assert_called_once_with(client, "pw")


if __name__ == "__main__":
    unittest.main()
