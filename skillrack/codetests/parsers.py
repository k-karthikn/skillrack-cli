"""Parsers for scheduled code-test pages (instructions, captcha gate).

Buttons are discovered by label. The challenge landing has the same
statement/captcha shape as a problem-detail page, so that parser is
reused instead of duplicating it here.
"""

from __future__ import annotations

import re

from ..htmltext import html_to_text
from ..htmlutil import find_button, node_id, parse_html
from ..problems.parsers_detail import parse_problem_detail
from ..scheduled import WINDOW_RE
from ..session import find_form_with_field
from ..solver.captcha_entry import CAPTCHA_FIELD
from .models import (
    COMPLETED_TEXT,
    PROCEED_NEXT_LABEL,
    RESUME_TEST_LABEL,
    START_TEST_LABEL,
    Challenge,
    CodeTestError,
    TestInstructions,
)

TEST_ID_RE = re.compile(r"\(Id=(\d+)\)")
TIME_REMAINING_RE = re.compile(r"Time Remaining:\s*(\d+\s*mins?)", re.IGNORECASE)
TOTAL_CHALLENGES_RE = re.compile(r"Total Challenges:\s*(\d+)", re.IGNORECASE)


def _label_id(html_or_root, label: str) -> str | None:
    root = parse_html(html_or_root) if isinstance(html_or_root, str) else html_or_root
    node = find_button(root, label)
    return node_id(node) if node is not None else None


def parse_instructions(html: str) -> TestInstructions:
    root = parse_html(html)
    if _label_id(root, RESUME_TEST_LABEL) is not None:
        raise CodeTestError(
            "test is already in progress (RESUME TEST shown); "
            "finish or resume it before using the CLI"
        )
    start_button = _label_id(root, START_TEST_LABEL)
    if start_button is None:
        raise CodeTestError("instructions page has no Start Test button")
    text = html_to_text(html)
    if "Negative Marking" in text or "Section Wise Cut-Off" in text:
        raise CodeTestError(
            "this scheduled test is an MCQ test, not a code test "
            "(Negative Marking / Section Wise Cut-Off shown)"
        )
    id_match = TEST_ID_RE.search(text)
    count_match = TOTAL_CHALLENGES_RE.search(text)
    if id_match is None or count_match is None:
        raise CodeTestError(
            "instructions page is not a code test (missing test Id / Total Challenges)"
        )
    time_match = TIME_REMAINING_RE.search(text)
    title = next((line for line in text.splitlines() if "(Id=" in line), "").strip()
    window_match = WINDOW_RE.search(text)
    return TestInstructions(
        test_id=int(id_match.group(1)),
        title=title,
        time_remaining=time_match.group(1) if time_match else None,
        total_challenges=int(count_match.group(1)),
        window=window_match.group(0) if window_match else None,
        start_button=start_button,
    )


def parse_challenge(html: str) -> Challenge:
    form = find_form_with_field(html, CAPTCHA_FIELD)
    if form is None:
        raise CodeTestError("challenge landing has no captcha form")
    detail = parse_problem_detail(html)
    if detail.captcha_png is None and not detail.captcha_present:
        raise CodeTestError("challenge landing has no captcha image")
    return Challenge(
        program_id=detail.program_id,
        title=detail.title,
        statement=detail.statement,
        time_limit_ms=detail.time_limit_ms,
        captcha_png=detail.captcha_png,
        form_action=form.action or "",
    )


def parse_proceed_next(fragment: str) -> tuple[str | None, str]:
    """Find the Proceed Next button and its onclick in a progress update."""
    node = find_button(parse_html(fragment), PROCEED_NEXT_LABEL)
    if node is None:
        return None, ""
    return node_id(node), node.attrs.get("onclick", "")


def is_completed(text: str) -> bool:
    return COMPLETED_TEXT in text
