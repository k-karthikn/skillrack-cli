"""Code-test reports: one-row-per-page list + per-test summary (docs/05)."""

from __future__ import annotations

import httpx

from ..datatable import page_payload, post_page
from ..httputil import check_response
from ..session import find_form_with_field, form_view_state
from .code_parse import (
    CODE_FORM_MARKER,
    CODE_PAGE_SIZE,
    CODE_TABLE,
    CodeReportRow,
    CodeSummary,
    find_view_button,
    parse_code_rows,
    parse_code_summary,
)
from .mcq import StatsError

CODE_PATH = "/faces/candidate/codereportcenter.xhtml"
MAX_CODE_REPORT_PAGES = 500


def _page_form(client: httpx.Client) -> tuple[str, str]:
    html = check_response(client.get(CODE_PATH), "code reports", StatsError)
    form = find_form_with_field(html, CODE_FORM_MARKER)
    if form is None:
        raise StatsError("code report form not found")
    return html, form_view_state(form, StatsError)


def _fetch_page(client: httpx.Client, view_state: str, first: int):
    data = page_payload(
        CODE_TABLE,
        view_state=view_state,
        form_marker=CODE_FORM_MARKER,
        first=first,
        rows=CODE_PAGE_SIZE,
        render=f"reportpanel {CODE_TABLE}",
        events=True,
        encode_feature=True,
    )
    return post_page(
        client, CODE_PATH, data,
        table_id=CODE_TABLE, error=StatsError, what="code reports page",
    )


def _view_summary(
    client: httpx.Client, html: str, view_state: str, row_index: int
) -> tuple[CodeSummary, str]:
    """Press View for the rendered row; return (summary, fresh ViewState)."""
    button = find_view_button(html, row_index)
    if button is None:
        raise StatsError(f"code report View button missing for row {row_index}")
    data = {
        button: button,
        CODE_FORM_MARKER: "1",
        "jakarta.faces.ViewState": view_state,
    }
    text = check_response(
        client.post(CODE_PATH, data=data), "code report summary", StatsError
    )
    summary = parse_code_summary(text)
    if summary is None:
        raise StatsError("code report summary not found in response")
    form = find_form_with_field(text, CODE_FORM_MARKER)
    if form is None:
        raise StatsError("code report form not found")
    return summary, form_view_state(form, StatsError)


def fetch_code_reports(
    client: httpx.Client, *, with_summaries: bool = False
) -> list[CodeReportRow]:
    """All code-test reports (list paginates one row per page).

    ``with_summaries`` also presses each row's View button, filling
    ``row.summary`` (the only place points/solved counts are shown).
    """
    html, view_state = _page_form(client)
    rows = parse_code_rows(html)
    if with_summaries and rows:
        rows[0].summary, view_state = _view_summary(client, html, view_state, 0)
    seen = {(r.name, r.schedule_id, r.test_id, r.window) for r in rows}
    index = len(rows)
    page_count = 0
    while page_count < MAX_CODE_REPORT_PAGES:
        fragment, view_state = _fetch_page(client, view_state, index)
        page_count += 1
        page_rows = parse_code_rows(fragment, start_index=index)
        if not page_rows:
            break
        new_rows = []
        for row in page_rows:
            key = (row.name, row.schedule_id, row.test_id, row.window)
            if key not in seen:
                seen.add(key)
                new_rows.append(row)
        if not new_rows:
            break
        if with_summaries:
            for row in new_rows:
                row.summary, view_state = _view_summary(
                    client, fragment, view_state, row.index
                )
        rows.extend(new_rows)
        index += len(page_rows)
    return rows


def fetch_code_summary(client: httpx.Client, row_index: int) -> CodeSummary:
    """Structured summary for one code test."""
    if row_index < 0:
        raise StatsError(f"code report row {row_index} out of range")
    html, view_state = _page_form(client)
    if row_index > 0:
        # View buttons exist only on the rendered page: paginate there.
        html, view_state = _fetch_page(client, view_state, row_index)
    if not parse_code_rows(html, start_index=row_index):
        raise StatsError(f"code report row {row_index} out of range")
    summary, _view_state = _view_summary(client, html, view_state, row_index)
    return summary
