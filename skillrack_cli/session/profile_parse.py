"""Unlocked manageprofile page parsing/formatting (resume: resume_parse)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .profile import html_to_text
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


def parse_profile(html: str) -> ProfileInfo:
    """Extract labelled fields from the unlocked manageprofile HTML."""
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
