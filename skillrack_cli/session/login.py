"""Container FORM login, session checks, and account identification."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from .client import (
    BASE_URL,
    GATE_PASSWORD_PLACEHOLDER,
    HOME_PATH,
    LOGIN_PAGE_PATH,
    LOGIN_PATH,
)

LOGIN_REJECTED_MARKERS = ("not valid", "invalid login", "login failed")


class AuthError(RuntimeError):
    """Login or re-authentication failed."""


class RejectedLogin(AuthError):
    """The site explicitly rejected the id/password combination ("Not Valid")."""


@dataclass
class Account:
    username: str
    name: str | None = None
    display: str | None = None
    login_id: str | None = None


def _cookie_names(client: httpx.Client) -> list[str]:
    try:
        return sorted({cookie.name for cookie in client.cookies.jar})
    except Exception:  # pragma: no cover - defensive
        return []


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

    # 1. Bootstrap. The JSF app keeps its own session, and the ALB hands out
    #    stickiness cookies on the first hit. Posting to /j_security_check
    #    with an empty jar skips both and the container accepts the login
    #    without the application ever seeing an authenticated session.
    try:
        page = client.get(LOGIN_PAGE_PATH)
    except httpx.HTTPError as exc:
        raise AuthError(f"cannot reach the login page: {exc}") from exc
    note(
        f"GET  {LOGIN_PAGE_PATH} -> {page.status_code} "
        f"cookies={_cookie_names(client)}"
    )

    # 2. Container FORM auth. Do not follow the redirect automatically: we
    #    want the raw response to distinguish "rejected" from "accepted".
    response = client.post(
        LOGIN_PATH,
        data={"j_username": username, "j_password": password},
        headers={"Referer": f"{BASE_URL}{LOGIN_PAGE_PATH}", "Origin": BASE_URL},
        follow_redirects=False,
    )
    note(
        f"POST {LOGIN_PATH} -> {response.status_code} "
        f"location={response.headers.get('location', '')!r} "
        f"cookies={_cookie_names(client)}"
    )

    body = response.text or ""
    rejected = any(marker in body.lower() for marker in LOGIN_REJECTED_MARKERS)
    still_login_form = 'name="j_password"' in body
    if rejected or (still_login_form and not response.is_redirect):
        raise RejectedLogin(
            'the site rejected that login id / password ("Not Valid")'
        )
    if response.status_code >= 500:
        raise AuthError(f"login endpoint returned HTTP {response.status_code}")

    # 3. Walk the redirect so the authenticated session is the one stored.
    if response.is_redirect:
        location = response.headers.get("location", "")
        follow = client.get(location)
        note(
            f"GET  {location} -> {follow.status_code} "
            f"cookies={_cookie_names(client)}"
        )


def is_authenticated(client: httpx.Client) -> bool:
    try:
        response = client.get(HOME_PATH)
    except httpx.HTTPError:
        return False
    if response.status_code != 200:
        return False
    text = response.text
    return "Logout" in text and GATE_PASSWORD_PLACEHOLDER not in text


def identify(client: httpx.Client) -> Account | None:
    """Read name + roll number from the authenticated page header.

    The header renders ``NAME-<roll>@<college>`` (e.g.
    ``KARTHIKEYAN K-113224041083@vec``), which is also the login id the
    form expects.
    """
    try:
        response = client.get(HOME_PATH)
    except httpx.HTTPError:
        return None
    if response.status_code != 200 or "Logout" not in response.text:
        return None
    text = re.sub(r"\s+", " ", response.text)
    match = re.search(
        r"([A-Z][A-Z0-9 .&'-]{1,60}?)-(\d{6,})@([A-Za-z]{2,})", text
    )
    if not match:
        return None
    name = match.group(1).strip()
    roll = match.group(2)
    college = match.group(3)
    login_id = f"{roll}@{college}"
    return Account(
        username=roll, name=name, display=f"{name}-{roll}", login_id=login_id
    )
