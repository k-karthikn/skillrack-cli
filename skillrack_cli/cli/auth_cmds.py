"""login / logout commands."""

from __future__ import annotations

import argparse
import getpass
import shutil
import sys

import httpx

from .. import credentials, session
from ..config import config_dir, cookies_path
from .context import fail


def cmd_login(args: argparse.Namespace) -> int:
    username = args.user or credentials.saved_username()
    if username and not args.user and credentials.get_password(username) is None:
        # Remembered id with no stored password behind it (e.g. an older
        # logout left the id behind): forget it and ask for the id again,
        # instead of pretending we still know who is logging in.
        credentials.forget_username()
        username = None
    if not username:
        username = input("SkillRack login id (e.g. 123456789012@vec): ").strip()
    if not username:
        return fail("a login id is required", 2)
    if "@" not in username:
        print(
            "note: login ids usually include the college suffix, "
            "e.g. 123456789012@vec",
            file=sys.stderr,
        )

    if args.password_stdin:
        password = sys.stdin.readline().rstrip("\n")
    else:
        password = getpass.getpass("SkillRack password: ")
        if not args.no_confirm:
            again = getpass.getpass("Repeat password: ")
            if password != again:
                return fail("passwords do not match")

    if not password:
        return fail("an empty password is not allowed", 2)

    if not credentials.available():
        return fail(
            "no credential store available (keyring: "
            f"{credentials.backend_name()}): cannot write the private file "
            "either -- check permissions on the config directory"
        )

    debug: list[str] = []
    try:
        account = session.authenticate(username, password, debug=debug)
    except session.RejectedLogin as exc:
        message = str(exc)
        if "@" not in username:
            message += " (this id has no college suffix -- try 123456789012@vec)"
        fail(message)
        if args.debug:
            for line in debug:
                print(f"  {line}", file=sys.stderr)
        else:
            print(
                "  re-run with --debug to see the request trace "
                "(cookie names only, never values)",
                file=sys.stderr,
            )
        return 1
    except session.AuthError as exc:
        fail(str(exc))
        if args.debug:
            for line in debug:
                print(f"  {line}", file=sys.stderr)
        else:
            print(
                "  re-run with --debug to see the request trace "
                "(cookie names only, never values)",
                file=sys.stderr,
            )
        return 1
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")

    who = account.name if account else username
    login_id = account.login_id if account and account.login_id else username
    try:
        stored_in = credentials.store_password(username, password)
        # Also file the secret under the canonical "roll@college" id, so later
        # lookups work whichever form the config remembers.
        if login_id != username:
            stored_in = credentials.store_password(login_id, password)
    except (credentials.CredentialStoreError, credentials.KeyringUnavailable) as exc:
        fail(str(exc))
        # The login itself succeeded and cookies are usable; report clearly.
        print(f"logged in as {who} ({login_id}), but password was not stored",
              file=sys.stderr)
        return 1
    print(f"logged in as {who} ({login_id})")
    print(f"session cached in {cookies_path()} (host: {session.saved_base_url()})")
    print(f"password stored in {stored_in}")
    return 0


def cmd_logout(_: argparse.Namespace) -> int:
    removed_password = credentials.forget_password()
    removed_cookies = session.clear_cookies()
    removed_username = credentials.forget_username()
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
