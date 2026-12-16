"""Login orchestration: host fallback, cached-session reuse."""

from __future__ import annotations

import httpx

from .account import Account, AuthError, RejectedLogin, identify, is_authenticated
from .client import (
    BASE_URLS,
    HOME_PATH,
    load_cookies,
    new_client,
    save_cookies,
    saved_base_url,
)
from .login import login


def _not_authenticated_reason(client: httpx.Client) -> str:
    try:
        probe = client.get(HOME_PATH)
        where, status, at_login = str(probe.url), probe.status_code, (
            'name="j_password"' in probe.text
        )
    except httpx.HTTPError:
        return "login was accepted but the follow-up request failed"
    if at_login:
        return f"login was accepted but {where} still shows the login page"
    return f"login was accepted but {where} is not authenticated (HTTP {status})"


def login_and_identify(
    client: httpx.Client,
    username: str,
    password: str,
    debug: list[str] | None = None,
) -> Account | None:
    login(client, username, password, debug=debug)
    if not is_authenticated(client):
        raise AuthError(_not_authenticated_reason(client))
    account = identify(client)
    save_cookies(client)
    return account


def authenticate(
    username: str, password: str, debug: list[str] | None = None
) -> Account:
    """Log in on whichever host actually keeps the session, and cache it.

    A rejected password raises immediately -- we never retry a rejection,
    to stay clear of any lockout policy. An *accepted* login that leaves
    the session unauthenticated is a plumbing problem, so the other host
    is tried.
    """
    problems: list[str] = []
    for base in BASE_URLS:
        client = new_client(base)
        trace: list[str] = []
        try:
            login(client, username, password, debug=trace)
        except RejectedLogin:
            if debug is not None:
                debug.extend(trace)
            raise
        except AuthError as exc:
            problems.append(f"{base}: {exc}")
            if debug is not None:
                debug.extend(trace)
            continue
        if is_authenticated(client):
            account = identify(client)
            save_cookies(client, base)
            if debug is not None:
                debug.extend(trace)
                debug.append(f"authenticated on {base}")
            return account or Account(username=username)
        problems.append(f"{base}: {_not_authenticated_reason(client)}")
        if debug is not None:
            debug.extend(trace)
    raise AuthError(" | ".join(problems) or "login failed")


def adopt_saved_session(client: httpx.Client) -> int:
    """Point ``client`` at the cached host and load its saved cookie jar."""
    client.base_url = httpx.URL(saved_base_url())
    client.cookies.clear()
    return load_cookies(client)


def ensure_session(
    client: httpx.Client,
    username: str | None = None,
    password: str | None = None,
) -> Account | None:
    """Reuse persisted cookies; fall back to a fresh login when they expired."""
    load_cookies(client)
    if is_authenticated(client):
        return identify(client)
    if username and password:
        account = authenticate(username, password)
        adopt_saved_session(client)
        return account
    return None
