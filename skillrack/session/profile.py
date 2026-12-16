"""Profile password gate, public-resume fetch, and HTML-to-text."""

from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx

from .client import GATE_PASSWORD_PLACEHOLDER, PROFILE_PATH
from .forms import find_form_with_field
from .login import AuthError


def unlock_profile(client: httpx.Client, password: str) -> str:
    """Submit the 'Your Current Password' gate and return the unlocked HTML.

    One attempt only: repeated bad passwords risk an account lockout, so
    a failure surfaces to the caller instead of being retried.
    """
    page = client.get(PROFILE_PATH)
    if page.status_code != 200:
        raise AuthError(f"profile page returned HTTP {page.status_code}")

    form = find_form_with_field(page.text, "j_id_3i:j_id_3l")
    if form is None:
        if GATE_PASSWORD_PLACEHOLDER not in page.text:
            return page.text  # already unlocked
        raise AuthError("could not find the profile password form")

    data = form.as_data()
    data["j_id_3i:j_id_3l"] = password

    # The browser sends only the password field, the form marker and the
    # ViewState (the <button> carries no value, so no button param is posted).
    response = client.post(PROFILE_PATH, data=data)
    if GATE_PASSWORD_PLACEHOLDER in response.text:
        raise AuthError("password rejected by the profile gate")
    return response.text


def profile_info(client: httpx.Client, html: str):
    """Parse an unlocked profile page and fetch its public resume."""
    from .profile_parse import parse_profile

    info = parse_profile(html)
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
    from .resume_parse import parse_resume

    if not profile_url:
        return None
    parts = [p for p in urlparse(profile_url).path.split("/") if p]
    if len(parts) < 3 or parts[0] != "profile":
        return None
    url = f"/faces/resume.xhtml?id={parts[1]}&key={parts[2]}"
    try:
        response = client.get(url)
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    return parse_resume(response.text)


def html_to_text(html: str) -> str:
    """Crude tag strip, good enough for printing a JSF page."""
    from html import unescape

    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h[1-6])>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = unescape(text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
