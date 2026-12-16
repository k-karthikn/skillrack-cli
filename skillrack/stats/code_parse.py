"""Code-test report parsing: list rows and summary dataclasses."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..htmltext import html_to_text

# JSF component ids (live-verified; docs/05).
CODE_FORM_MARKER = "j_id_3i_SUBMIT"
CODE_TABLE = "tbl"
CODE_VIEW_BUTTON = "tbl:0:j_id_3y"
CODE_PAGE_SIZE = 1  # the list paginates one row per page

SCHEDULE_RE = re.compile(r"\(ScheduleId-\s*(\d+)\)\(Id-\s*(\d+)\)")
CODE_SUMMARY_RE = re.compile(
    r"Total Challenges:\s*(\d+)\s+Solved:\s*(\d+)\s+Points:\s*([\d.]+)\s+"
    r"Resume Count:\s*(\d+)"
)
WINDOW_RE = re.compile(
    r"(\d{1,2}-[A-Za-z]{3}-\d{4} \d{1,2}:\d{2})\s*to\s*"
    r"(\d{1,2}-[A-Za-z]{3}-\d{4} \d{1,2}:\d{2})"
)


@dataclass
class CodeReportRow:
    index: int
    name: str
    schedule_id: str
    test_id: str
    window: str


@dataclass
class CodeSummary:
    total: int
    solved: int
    points: str
    resume_count: int


def parse_code_rows(html: str, start_index: int = 0) -> list[CodeReportRow]:
    """One code-report block per page fragment (or all on a full page)."""
    text = html_to_text(html)
    rows: list[CodeReportRow] = []
    for match in SCHEDULE_RE.finditer(text):
        before = text[: match.start()]
        name_lines = [line.strip() for line in before.splitlines() if line.strip()]
        name = name_lines[-1] if name_lines else ""
        window_match = WINDOW_RE.search(text[match.end(): match.end() + 200])
        window = (
            f"{window_match.group(1)} to {window_match.group(2)}"
            if window_match
            else ""
        )
        rows.append(
            CodeReportRow(
                index=start_index + len(rows),
                name=name,
                schedule_id=match.group(1),
                test_id=match.group(2),
                window=window,
            )
        )
    return rows


def parse_code_summary(html: str) -> CodeSummary | None:
    match = CODE_SUMMARY_RE.search(html_to_text(html))
    if not match:
        return None
    return CodeSummary(
        total=int(match.group(1)),
        solved=int(match.group(2)),
        points=match.group(3),
        resume_count=int(match.group(4)),
    )
