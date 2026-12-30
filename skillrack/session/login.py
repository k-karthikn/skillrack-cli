"""Container FORM login over httpx."""

from __future__ import annotations

from collections.abc import Callable

import httpx

from .account import AuthError, RejectedLogin
from .client import LOGIN_PAGE_PATH, LOGIN_PATH

LOGIN_REJECTED_MARKERS = ("not valid", "invalid login", "login failed")


def _cookie_names(client: httpx.Client) -> list[str]:
    return sorted({cookie.name for cookie in client.cookies.jar})


def _login_get(client: httpx.Client, note: Callable[[str], None]) -> None:
    # Bootstrap: the JSF app keeps its own session, and the ALB hands out
    # stickiness cookies on the first hit. Posting to /j_security_check
    # with an empty jar skips both and the container accepts the login
    # without the application ever seeing an authenticated session.
    try:
        page = client.get(LOGIN_PAGE_PATH)
    except httpx.HTTPError as exc:
        raise AuthError(f"cannot reach the login page: {exc}") from exc
    note(
        f"GET  {LOGIN_PAGE_PATH} -> {page.status_code} "
        f"cookies={_cookie_names(client)}"
    )


def _login_post(
    client: httpx.Client,
    username: str,
    password: str,
    note: Callable[[str], None],
) -> httpx.Response:
    # Do not follow the redirect automatically: we want the raw response
    # to distinguish "rejected" from "accepted".
    # Origin/Referer must match the host the client is actually pointed at
    # (the apex fallback authenticates on https://skillrack.com).
    base = str(client.base_url).rstrip("/")
    try:
        response = client.post(
            LOGIN_PATH,
            data={"j_username": username, "j_password": password},
            headers={
                "Referer": f"{base}{LOGIN_PAGE_PATH}",
                "Origin": base,
            },
            follow_redirects=False,
        )
    except httpx.HTTPError as exc:
        raise AuthError(f"login request failed: {exc}") from exc
    note(
        f"POST {LOGIN_PATH} -> {response.status_code} "
        f"location={response.headers.get('location', '')!r} "
        f"cookies={_cookie_names(client)}"
    )
    return response


def _follow_login_redirect(
    client: httpx.Client, response: httpx.Response, note: Callable[[str], None]
) -> None:
    if not response.is_redirect:
        return
    location = response.headers.get("location", "")
    try:
        follow = client.get(location)
    except httpx.HTTPError as exc:
        raise AuthError(f"login redirect failed: {exc}") from exc
    note(
        f"GET  {location} -> {follow.status_code} "
        f"cookies={_cookie_names(client)}"
    )


def login(
    client: httpx.Client,
    username: str,
    password: str,
    debug: list[str] | None = None,
) -> None:
    """Authenticate against ``/j_security_check`` the way a browser does.

    ``debug`` (optional list) receives a step-by-step trace with **cookie
    names only** -- never values -- so a failure can be reported without
    leaking a session.
    """

    def note(message: str) -> None:
        if debug is not None:
            debug.append(message)

    if not username or not password:
        raise AuthError("username and password are required")

    _login_get(client, note)
    response = _login_post(client, username, password, note)
    body = response.text or ""
    rejected = any(marker in body.lower() for marker in LOGIN_REJECTED_MARKERS)
    still_login_form = 'name="j_password"' in body
    if rejected or (still_login_form and not response.is_redirect):
        raise RejectedLogin(
            'the site rejected that login id / password ("Not Valid")'
        )
    if response.status_code >= 500:
        raise AuthError(f"login endpoint returned HTTP {response.status_code}")
    _follow_login_redirect(client, response, note)
