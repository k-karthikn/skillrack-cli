"""Unlocked manageprofile page parsing/formatting (resume: resume_parse)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..htmltext import html_to_text
from .resume_parse import ResumeInfo, resume_lines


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


_PROFILE_PREFIXES = (
    ("Id:", "user_id"),
    ("ResumeId:", "resume_id"),
    ("Regn:", "registration"),
    ("LoginId:", "login_id"),
    ("Valid Till:", "valid_till"),
)


def _apply_header(info: ProfileInfo, text: str) -> None:
    header = re.search(
        r"([A-Z][A-Z0-9 .&'-]{1,60}?)-(\d{6,})@([A-Za-z]{2,})", text
    )
    if header:
        info.name = header.group(1).strip()
        info.login_id = f"{header.group(2)}@{header.group(3)}"


def _apply_prefixed_line(info: ProfileInfo, line: str) -> bool:
    for prefix, attr in _PROFILE_PREFIXES:
        if line.startswith(prefix):
            setattr(info, attr, line.split(":", 1)[1].strip())
            return True
    if line.startswith("http"):
        info.profile_url = line
        return True
    return False


def _apply_detail_lines(info: ProfileInfo, lines: list[str]) -> None:
    in_plans = False
    in_college = False
    college_lines: list[str] = []
    for line in lines:
        if _apply_prefixed_line(info, line):
            continue
        if line == "Your College Plan & Access":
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


def _parse_email(html: str) -> str | None:
    email_match = re.search(
        r'name="[^"]*:email"[^>]*value="([^"]*)"', html
    ) or re.search(r'value="([^"]*)"[^>]*placeholder="Password Recovery Email"', html)
    if email_match and email_match.group(1):
        return email_match.group(1)
    return None


def parse_profile(html: str) -> ProfileInfo:
    """Extract labelled fields from the unlocked manageprofile HTML."""
    info = ProfileInfo()
    text = html_to_text(html)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    _apply_header(info, text)
    _apply_detail_lines(info, lines)
    info.recovery_email = _parse_email(html)
    return info


def format_profile(info: ProfileInfo, resume: ResumeInfo | None = None) -> str:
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
    if resume is not None:
        lines.extend(resume_lines(resume))
    return "\n".join(lines)
