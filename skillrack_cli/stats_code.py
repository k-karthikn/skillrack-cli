"""Code-test reports: one-row-per-page list + per-test summary (docs/05)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from .partial import partial_updates, viewstate_of_partial
from .problems.nav import check_response
from .session import find_form_with_field, html_to_text
from .stats_mcq import StatsError

CODE_PATH = "/faces/candidate/codereportcenter.xhtml"
SCHEDULE_RE = re.compile(r"\(ScheduleId-\s*(\d+)\)\(Id-\s*(\d+)\)")
CODE_SUMMARY_RE = re.compile(
    r"Total Challenges:\s*(\d+)\s+Solved:\s*(\d+)\s+Points:\s*([\d.]+)\s+Resume Count:\s*(\d+)"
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


def parse_code_rows(html: str, start_index: int = 0) -> list[CodeReportRow]:
    """One code-report block per page fragment (or all on a full page)."""
    text = html_to_text(html)
    rows: list[CodeReportRow] = []
    for match in SCHEDULE_RE.finditer(text):
        before = text[: match.start()]
        name_lines = [l.strip() for l in before.splitlines() if l.strip()]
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


def _page_form(client: httpx.Client):
    html = check_response(client.get(CODE_PATH), "code reports")
    form = find_form_with_field(html, "j_id_3i_SUBMIT")
    if form is None:
        raise StatsError("code report form not found")
    return html, dict(form.fields)["jakarta.faces.ViewState"]


def _fetch_page(client: httpx.Client, view_state: str, first: int):
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": "tbl",
        "jakarta.faces.partial.execute": "tbl",
        "jakarta.faces.partial.render": "reportpanel tbl",
        "jakarta.faces.behavior.event": "page",
        "jakarta.faces.partial.event": "page",
        "tbl_pagination": "true",
        "tbl_first": str(first),
        "tbl_rows": "1",
        "tbl_skipChildren": "true",
        "tbl_encodeFeature": "true",
        "j_id_3i_SUBMIT": "1",
        "jakarta.faces.ViewState": view_state,
    }
    xml_text = check_response(client.post(CODE_PATH, data=data), "code reports page")
    return (
        partial_updates(xml_text).get("tbl", ""),
        viewstate_of_partial(xml_text, view_state),
    )


def fetch_code_reports(client: httpx.Client) -> list[CodeReportRow]:
    """All code-test reports (list paginates one row per page)."""
    html, view_state = _page_form(client)
    rows = parse_code_rows(html)
    index = len(rows)
    while True:
        fragment, view_state = _fetch_page(client, view_state, index)
        page_rows = parse_code_rows(fragment, start_index=index)
        if not page_rows:
            break
        rows.extend(page_rows)
        index += len(page_rows)
    return rows


def fetch_code_summary(client: httpx.Client, row_index: int) -> str:
    """Summary line for one code test (Total/Solved/Points/Resume Count)."""
    html, view_state = _page_form(client)
    if row_index > 0:
        # View buttons exist only on the rendered page: paginate there.
        _fragment, view_state = _fetch_page(client, view_state, row_index)
        button_row = 0
    else:
        button_row = 0
    button = f"tbl:{button_row}:j_id_3y"
    data = {
        button: button,
        "j_id_3i_SUBMIT": "1",
        "jakarta.faces.ViewState": view_state,
    }
    summary_html = check_response(
        client.post(CODE_PATH, data=data), "code report summary"
    )
    match = CODE_SUMMARY_RE.search(html_to_text(summary_html))
    if not match:
        raise StatsError("code report summary not found in response")
    return (
        f"Total Challenges: {match.group(1)}  Solved: {match.group(2)}  "
        f"Points: {match.group(3)}  Resume Count: {match.group(4)}"
    )
