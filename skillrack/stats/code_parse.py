"""Code-test report parsing: list rows and summary dataclasses."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..htmltext import html_to_text

# JSF component ids (live-verified; docs/05).
CODE_FORM_MARKER = "j_id_3i_SUBMIT"
CODE_TABLE = "tbl"
# The row suffix is the datatable's global row index, not the page slot:
# page N of the one-row-per-page list renders `tbl:N:j_id_3y`.
CODE_VIEW_BUTTON = "tbl:{index}:j_id_3y"
CODE_PAGE_SIZE = 1  # the list paginates one row per page

SCHEDULE_RE = re.compile(r"\(ScheduleId-\s*(\d+)\)\(Id-\s*(\d+)\)")
# "Total Challenges" is a comma list of per-set counts, e.g. "2,4".
CODE_SUMMARY_RE = re.compile(
    r"Total Challenges:\s*([\d,]+)\s+Solved:\s*(\d+)\s+Points:\s*([\d.]+)\s+"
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
    summary: CodeSummary | None = None


@dataclass
class CodeSummary:
    challenges: str  # raw site value: a per-set comma list such as "2,4"
    solved: int
    points: str
    resume_count: int

    @property
    def total(self) -> int:
        """Challenge count: the sum of the site's comma-separated parts."""
        return sum(int(part) for part in self.challenges.split(",") if part)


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


def find_view_button(html: str, row_index: int) -> str | None:
    """The View button id for row ``row_index`` when it is rendered in ``html``."""
    button = CODE_VIEW_BUTTON.format(index=row_index)
    return button if f'id="{button}"' in html else None


def parse_code_summary(html: str) -> CodeSummary | None:
    match = CODE_SUMMARY_RE.search(html_to_text(html))
    if not match:
        return None
    return CodeSummary(
        challenges=match.group(1),
        solved=int(match.group(2)),
        points=match.group(3),
        resume_count=int(match.group(4)),
    )
