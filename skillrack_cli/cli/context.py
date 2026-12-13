"""Shared CLI context: program name, failure printing, session clients."""

from __future__ import annotations

import getpass
import sys

import httpx

from .. import credentials, session

PROG = "skillrack-cli"


def fail(message: str, code: int = 1) -> int:
    print(f"{PROG}: {message}", file=sys.stderr)
    return code


# Back-compat alias (older internal name).
_fail = fail


def client() -> httpx.Client:
    return session.new_client(session.saved_base_url())


def stored_secret(ask: bool) -> str | None:
    password = credentials.get_password()
    if password:
        return password
    if not ask:
        return None
    return getpass.getpass("SkillRack password: ")


def session_client() -> tuple[httpx.Client, session.Account | None]:
    """A client that is actually authenticated, even if login moved hosts."""
    http_client = client()
    username = credentials.saved_username()
    password = credentials.get_password(username)
    account = session.ensure_session(http_client, username, password)
    if account is not None and not session.is_authenticated(http_client):
        # authenticate() fell back to the other host and saved that cookie jar
        http_client = client()
        session.load_cookies(http_client)
    return http_client, account


def require_client() -> httpx.Client | None:
    """An authenticated httpx client, or None when there is no session."""
    http_client, account = session_client()
    return http_client if account is not None else None


# Back-compat private aliases.
_client = client
_stored_secret = stored_secret
_session_client = session_client
_require_client = require_client
