"""Login error/account models + authenticated-page identity parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from .client import GATE_PASSWORD_PLACEHOLDER, HOME_PATH

IDENTITY_RE = re.compile(
    r"([A-Z][A-Z0-9 .&'-]{1,60}?)-(\d{6,})@([A-Za-z]{2,})"
)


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


def _home_page(client: httpx.Client) -> str | None:
    """GET the authenticated home page text; None on error or non-200."""
    try:
        response = client.get(HOME_PATH)
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    return response.text


def _authenticated(text: str | None) -> bool:
    return (
        text is not None
        and "Logout" in text
        and GATE_PASSWORD_PLACEHOLDER not in text
    )


def _account_from(text: str) -> Account | None:
    """Read name + roll number from the authenticated page header.

    The header renders ``NAME-<roll>@<college>`` (e.g.
    ``TEST USER-123456789012@vec``), which is also the login id the
    form expects.
    """
    match = IDENTITY_RE.search(re.sub(r"\s+", " ", text))
    if not match:
        return None
    name = match.group(1).strip()
    roll = match.group(2)
    college = match.group(3)
    return Account(
        username=roll, name=name, display=f"{name}-{roll}",
        login_id=f"{roll}@{college}",
    )


def probe_session(client: httpx.Client) -> tuple[bool, Account | None]:
    """One GET answers both "logged in?" and "who?" for the session.

    The auth check and the identity parse read the same profile page,
    so they share one request (was two GETs per check).
    """
    text = _home_page(client)
    if not _authenticated(text):
        return False, None
    assert text is not None
    return True, _account_from(text)


def is_authenticated(client: httpx.Client) -> bool:
    return probe_session(client)[0]


def identify(client: httpx.Client) -> Account | None:
    """Read name + roll number from the authenticated page header."""
    return probe_session(client)[1]
