"""Profile password gate + crude HTML-to-text for printing JSF pages."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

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


@dataclass
class ProfileInfo:
    name: str | None = None
    login_id: str | None = None
    user_id: str | None = None
    resume_id: str | None = None
    registration: str | None = None
    profile_url: str | None = None
    valid_till: str | None = None
    recovery_email: str | None = None
    plans: dict[str, str] = field(default_factory=dict)
    college: str | None = None
    degree: str | None = None
    mentor: str | None = None


def parse_profile(html: str) -> ProfileInfo:
    """Extract the meaningful fields from the unlocked profile page.

    The page renders lots of editor/theme/language chrome; profile show
    previously dumped all of it (manual_test.md §2). Line-based parsing
    over html_to_text output is enough for the labelled fields.
    """
    info = ProfileInfo()
    text = html_to_text(html)
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    header = re.search(
        r"([A-Z][A-Z0-9 .&'-]{1,60}?)-(\d{6,})@([A-Za-z]{2,})", text
    )
    if header:
        info.name = header.group(1).strip()
        info.login_id = f"{header.group(2)}@{header.group(3)}"

    in_plans = False
    in_college = False
    college_lines: list[str] = []
    for line in lines:
        if line.startswith("Id:"):
            info.user_id = line.split(":", 1)[1].strip()
        elif line.startswith("ResumeId:"):
            info.resume_id = line.split(":", 1)[1].strip()
        elif line.startswith("Regn:"):
            info.registration = line.split(":", 1)[1].strip()
        elif line.startswith("LoginId:"):
            info.login_id = line.split(":", 1)[1].strip()
        elif line.startswith("Valid Till:"):
            info.valid_till = line.split(":", 1)[1].strip()
        elif line.startswith("http"):
            info.profile_url = line
        elif line == "Your College Plan & Access":
            in_plans = True
        elif in_plans:
            match = re.match(r"^(.+):\s*(Yes|No)$", line)
            if match:
                info.plans[match.group(1).strip()] = match.group(2)
            elif line.startswith("View the plans"):
                in_plans = False
        elif line == "Additional Details:":
            in_college = True
        elif in_college:
            if line.startswith("Mentor:"):
                info.mentor = line.split(":", 1)[1].strip()
                in_college = False  # block ends at Mentor on the real page
            elif not line.startswith(("College Telegram", "Check")):
                college_lines.append(line)
    if college_lines:
        info.college = college_lines[0]
        info.degree = " ".join(college_lines[1:]) or None

    email_match = re.search(
        r'name="[^"]*:email"[^>]*value="([^"]*)"', html
    ) or re.search(r'value="([^"]*)"[^>]*placeholder="Password Recovery Email"', html)
    if email_match and email_match.group(1):
        info.recovery_email = email_match.group(1)
    return info


def format_profile(info: ProfileInfo) -> str:
    rows = [
        ("Name", info.name),
        ("Login ID", info.login_id),
        ("User ID", info.user_id),
        ("Resume ID", info.resume_id),
        ("Registration", info.registration),
        ("Profile URL", info.profile_url),
        ("Valid Till", info.valid_till),
        ("Recovery Email", info.recovery_email),
        ("College", info.college),
        ("Degree", info.degree),
        ("Mentor", info.mentor),
    ]
    lines = [f"{label}: {value}" for label, value in rows if value]
    if info.plans:
        plans = ", ".join(f"{k}={v}" for k, v in info.plans.items())
        lines.append(f"Plans: {plans}")
    return "\n".join(lines)


def html_to_text(html: str) -> str:
    """Crude tag strip, good enough for printing a JSF page."""
    from html import unescape

    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h[1-6])>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = unescape(text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
