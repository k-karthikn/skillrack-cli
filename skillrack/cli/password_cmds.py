"""`profile change-password` command."""

from __future__ import annotations

import argparse
import getpass
import os
import sys

import httpx

from .. import credentials, session
from .context import fail, save_session, session_client, stored_secret


def _prompt_new_password() -> str | None:
    try:
        first = getpass.getpass("New SkillRack password: ")
        again = getpass.getpass("Repeat new password: ")
    except (EOFError, OSError) as exc:
        fail(f"could not read password: {exc}")
        return None
    if not first:
        fail("an empty password is not allowed")
        return None
    if first != again:
        fail("passwords do not match")
        return None
    return first


def _update_stored_password(new_password: str, login_id: str | None) -> int:
    try:
        stored = credentials.update_password(new_password, login_id=login_id)
    except (
        credentials.CredentialStoreError,
        credentials.KeyringUnavailable,
        OSError,
    ) as exc:
        fail(str(exc))
        print(
            "password changed on the site, but the stored password was not "
            "updated -- run `login` with the new password",
            file=sys.stderr,
        )
        return 1
    print(f"stored password updated in {stored}")
    if os.environ.get("SKILLRACK_PASSWORD"):
        print(
            "warning: SKILLRACK_PASSWORD is set and overrides the stored "
            "password -- update or unset it",
            file=sys.stderr,
        )
    return 0


def cmd_profile_change_password(args: argparse.Namespace) -> int:
    if not getattr(args, "yes", False):
        return fail(
            "changing the account password is state-changing -- "
            "pass --yes to confirm",
            2,
        )
    http_client, account = session_client()
    if account is None:
        return fail("not logged in -- run 'login' first")
    current_password = stored_secret(ask=args.ask_password)
    if not current_password:
        return fail(
            "no password available to unlock the profile gate. run `login` "
            "once, or `profile change-password --ask-password`"
        )
    new_password = _prompt_new_password()
    if new_password is None:
        return 1
    try:
        message = session.change_password(
            http_client, current_password, new_password
        )
    except session.PasswordChangeError as exc:
        return fail(str(exc))
    except session.AuthError as exc:
        return fail(str(exc))
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    save_session(http_client)
    print(message or "password changed")
    login_id = getattr(account, "login_id", None)
    return _update_stored_password(new_password, login_id)
