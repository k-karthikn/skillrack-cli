"""Fetch/parse the daily page and unlock its editor via captcha."""

from __future__ import annotations

import re
from pathlib import Path

import httpx

from ..htmltext import html_to_text
from ..nav import get_html as _get_html
from ..problems.parsers_detail import parse_problem_detail
from ..solver.captcha_entry import CaptchaPrompt, submit_captcha
from ..solver.models import Editor
from .models import (
    DAILY_KINDS,
    DAILY_PATH,
    DailyCompleted,
    DailyError,
    DailyNotEligible,
    DailyProgram,
)

GATE_RE = re.compile(
    r"You must have solved at least\s+(\d+)\s+programs.*?"
    r"You have solved only\s+(\d+)",
    re.DOTALL,
)
COMPLETED_TEXT = "You have already completed the daily challenge/test."


def normalize_kind(kind: str) -> str:
    key = kind.strip().upper()
    if key not in DAILY_KINDS:
        raise DailyError(
            f"unknown daily kind {kind!r} (expected one of {', '.join(DAILY_KINDS)})"
        )
    return key


def daily_path(kind: str = "DC") -> str:
    return f"{DAILY_PATH}?k={normalize_kind(kind)}"


def parse_daily(html: str, kind: str = "DC") -> DailyProgram:
    """Parse a daily page (gate / completed card / challenge + captcha)."""
    key = normalize_kind(kind)
    text = html_to_text(html)
    gate = GATE_RE.search(text)
    if gate is not None:
        raise DailyNotEligible(required=int(gate.group(1)), solved=int(gate.group(2)))
    if COMPLETED_TEXT in text:
        return DailyProgram(kind=key, label=DAILY_KINDS[key], completed=True)
    detail = parse_problem_detail(html)
    if detail.program_id is None or not detail.captcha_present:
        raise DailyError("daily page has no challenge (missing ProgramID/captcha)")
    return DailyProgram(kind=key, label=DAILY_KINDS[key], detail=detail)


def get_daily(client: httpx.Client, kind: str = "DC") -> DailyProgram:
    html = _get_html(
        client, daily_path(kind), DAILY_KINDS[normalize_kind(kind)], DailyError
    )
    return parse_daily(html, kind)


def open_daily(
    client: httpx.Client,
    kind: str = "DC",
    captcha_answer: int | None = None,
    captcha_prompt: CaptchaPrompt = None,
    *,
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
) -> Editor:
    """Get the daily page, solve the captcha gate, return its editor.

    Unlocks the editor only; Save/Run are separate (see solver.api).
    """
    path = daily_path(kind)
    key = normalize_kind(kind)
    html = _get_html(client, path, DAILY_KINDS[key], DailyError)
    program = parse_daily(html, key)
    if program.completed or program.detail is None:
        raise DailyCompleted(key)
    return submit_captcha(
        client,
        html,
        program.detail,
        captcha_answer,
        captcha_prompt,
        fallback_path=path,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )
