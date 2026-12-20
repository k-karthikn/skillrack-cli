"""whoami / profile show / status commands."""

from __future__ import annotations

import argparse
import getpass
import shutil

import httpx

from .. import credentials, session
from ..config import config_dir
from ..htmltext import html_to_text
from . import ui
from .context import (
    PROG,
    client,
    fail,
    save_session,
    session_client,
    stored_secret,
)


def cmd_whoami(_: argparse.Namespace) -> int:
    if not credentials.saved_username() and not session.has_saved_cookies():
        return fail("not logged in -- run 'login' first")
    _http_client, account = session_client()
    if account is None:
        return fail("session expired and no stored password -- run 'login'")
    print(f"name:     {account.name or 'unknown'}")
    print(f"roll:     {account.username}")
    if account.login_id:
        print(f"login id: {account.login_id}")
    print("session:  authenticated")
    print(f"credential store: {credentials.backend_name()}")
    stored = "yes" if credentials.get_password() else "no"
    print(f"stored password: {stored}")
    if stored == "no":
        print(
            "  (cookies alone are enough for whoami, but `profile show` needs\n"
            "   the password -- run `login` once to store it)"
        )
    return 0


def cmd_profile_show(args: argparse.Namespace) -> int:
    http_client, account = session_client()
    if account is None:
        if not args.ask_password:
            return fail("not logged in -- run 'login' first")
        username = credentials.saved_username() or input(
            "SkillRack login id (e.g. 123456789012@vec): "
        ).strip()
        if not username:
            return fail("a login id is required", 2)
        password = getpass.getpass("SkillRack password: ")
        try:
            account = session.authenticate(username, password)
        except session.RejectedLogin:
            return fail("the site rejected that login id / password")
        except (session.AuthError, httpx.HTTPError) as exc:
            return fail(str(exc))
        http_client = client()
        session.load_cookies(http_client)
    password = stored_secret(ask=args.ask_password)
    if not password:
        return fail(
            "no password available to unlock the profile gate. "
            f"run `{PROG} login` once (stores it in the OS keyring, or a "
            "private 0600 file when no keyring is available), or "
            f"run `{PROG} profile show --ask-password` to type it for this command only."
        )
    try:
        html = session.unlock_profile(http_client, password)
    except session.AuthError as exc:
        return fail(str(exc))
    save_session(http_client)
    if args.raw:
        print(html)
        return 0
    info, resume = session.profile_info(http_client, html)
    # Same renderer as interactive Profile: styled on a TTY, exact plain
    # text when piped (--raw above stays the explicit full-HTML escape hatch).
    ui.print_profile_text(
        session.format_profile(info, resume) or html_to_text(html))
    return 0


def cmd_status(_: argparse.Namespace) -> int:
    has_password = bool(credentials.get_password())
    username = credentials.saved_username()
    print(f"config dir:  {config_dir()}")
    has_config = config_dir().joinpath("config.json").exists()
    print(f"config file: {'present' if has_config else 'missing (written by login)'}")
    print(f"cookies:     {'present' if session.has_saved_cookies() else 'missing'}")
    print(f"username:    {username or 'unset (run login)'}")
    print(f"cred store:  {credentials.backend_name()}")
    print(f"password:    {'stored' if has_password else 'not stored (run login)'}")
    if session.has_saved_cookies() and not has_password:
        print(
            "\nsession cookies are cached, so `whoami` works, but commands that lift a\n"
            "password gate (`profile show`) need the password: run `login` once."
        )
    return 0


def cmd_logout(_: argparse.Namespace) -> int:
    try:
        removed_password = credentials.forget_password()
        removed_cookies = session.clear_cookies()
        removed_username = credentials.forget_username()
    except OSError as exc:
        return fail(f"could not clear stored session data: {exc}")
    profile = config_dir() / "watch-profile"
    had_profile = profile.exists()
    if had_profile:
        shutil.rmtree(profile, ignore_errors=True)
    print("removed stored password" if removed_password else "no stored password")
    print("removed cached session" if removed_cookies else "no cached session")
    print("removed stored login id" if removed_username else "no stored login id")
    if had_profile and not profile.exists():
        print("removed watch browser profile")
    return 0
