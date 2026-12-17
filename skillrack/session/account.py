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
    ``TEST USER-123456789012@vec``), which is also the login id the
    form expects.
    """
    try:
        response = client.get(HOME_PATH)
    except httpx.HTTPError:
        return None
    if response.status_code != 200 or "Logout" not in response.text:
        return None
    text = re.sub(r"\s+", " ", response.text)
    match = IDENTITY_RE.search(text)
    if not match:
        return None
    name = match.group(1).strip()
    roll = match.group(2)
    college = match.group(3)
    login_id = f"{roll}@{college}"
    return Account(
        username=roll, name=name, display=f"{name}-{roll}", login_id=login_id
    )
