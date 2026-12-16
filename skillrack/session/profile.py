"""Profile password gate and public-resume fetch."""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx

from . import profile_parse, resume_parse
from .account import AuthError
from .client import GATE_PASSWORD_PLACEHOLDER, PROFILE_PATH
from .forms import find_form_with_field, form_view_state

logger = logging.getLogger(__name__)

PROFILE_PASSWORD_FIELD = "j_id_3i:j_id_3l"
PROFILE_FORM_ID = "j_id_3i"
PROFILE_FORM_MARKER = "j_id_3i_SUBMIT"


def unlock_profile(client: httpx.Client, password: str) -> str:
    """Submit the 'Your Current Password' gate and return the unlocked HTML.

    One attempt only: repeated bad passwords risk an account lockout, so
    a failure surfaces to the caller instead of being retried.
    """
    try:
        page = client.get(PROFILE_PATH)
    except httpx.HTTPError as exc:
        raise AuthError(f"profile page request failed: {exc}") from exc
    if page.status_code != 200:
        raise AuthError(f"profile page returned HTTP {page.status_code}")

    if 'name="j_password"' in page.text and "Logout" not in page.text:
        raise AuthError("session expired -- run 'skillrack-cli login'")
    form = find_form_with_field(page.text, PROFILE_PASSWORD_FIELD)
    if form is None:
        if GATE_PASSWORD_PLACEHOLDER not in page.text:
            return page.text  # already unlocked
        raise AuthError("could not find the profile password form")

    view_state = form_view_state(form, AuthError)
    fields = dict(form.fields)
    # The browser sends only the password field, the form marker and the
    # ViewState (the <button> carries no value, so no button param is posted).
    data = {
        PROFILE_PASSWORD_FIELD: password,
        PROFILE_FORM_MARKER: fields.get(PROFILE_FORM_MARKER, "1"),
        "jakarta.faces.ViewState": view_state,
    }
    try:
        response = client.post(PROFILE_PATH, data=data)
    except httpx.HTTPError as exc:
        raise AuthError(f"profile gate request failed: {exc}") from exc
    if 'name="j_password"' in response.text and "Logout" not in response.text:
        raise AuthError("session expired -- run 'skillrack-cli login'")
    if response.status_code != 200:
        raise AuthError(f"profile gate returned HTTP {response.status_code}")
    if GATE_PASSWORD_PLACEHOLDER in response.text:
        raise AuthError("password rejected by the profile gate")
    return response.text


def profile_info(client: httpx.Client, html: str):
    """Parse an unlocked profile page and fetch its public resume."""
    info = profile_parse.parse_profile(html)
    return info, fetch_resume(client, info.profile_url)


def load_profile(client: httpx.Client, password: str):
    """Unlock the gate once, then parse + resume.

    The one fetch path shared by CLI `profile show`, interactive Profile,
    and the library facade -- rendering is the caller's choice.
    """
    return profile_info(client, unlock_profile(client, password))


def fetch_resume(client: httpx.Client, profile_url: str | None):
    """Public resume page for a profile URL (best-effort; None on failure).

    /profile/<id>/<key> maps to faces/resume.xhtml?id=<id>&key=<key>
    (the profile page's View button target). No auth required by the
    site, but the caller's session cookies are harmless to send.
    """
    if not profile_url:
        return None
    parts = [p for p in urlparse(profile_url).path.split("/") if p]
    if len(parts) < 3 or parts[0] != "profile":
        return None
    url = f"/faces/resume.xhtml?id={parts[1]}&key={parts[2]}"
    try:
        response = client.get(url)
    except httpx.HTTPError as exc:
        logger.warning("resume fetch failed for %s: %s", profile_url, exc)
        return None
    if response.status_code != 200:
        logger.warning(
            "resume fetch for %s returned HTTP %s", profile_url,
            response.status_code,
        )
        return None
    return resume_parse.parse_resume(response.text)


