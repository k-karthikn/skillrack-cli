"""Code-test reports: one-row-per-page list + per-test summary (docs/05)."""

from __future__ import annotations

import httpx

from ..httputil import check_response
from ..partial import PartialResponseError, partial_updates, viewstate_of_partial
from ..session import find_form_with_field, form_view_state
from .code_parse import (
    CODE_FORM_MARKER,
    CODE_PAGE_SIZE,
    CODE_TABLE,
    CODE_VIEW_BUTTON,
    CodeReportRow,
    CodeSummary,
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
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": CODE_TABLE,
        "jakarta.faces.partial.execute": CODE_TABLE,
        "jakarta.faces.partial.render": f"reportpanel {CODE_TABLE}",
        "jakarta.faces.behavior.event": "page",
        "jakarta.faces.partial.event": "page",
        f"{CODE_TABLE}_pagination": "true",
        f"{CODE_TABLE}_first": str(first),
        f"{CODE_TABLE}_rows": str(CODE_PAGE_SIZE),
        f"{CODE_TABLE}_skipChildren": "true",
        f"{CODE_TABLE}_encodeFeature": "true",
        CODE_FORM_MARKER: "1",
        "jakarta.faces.ViewState": view_state,
    }
    xml_text = check_response(
        client.post(CODE_PATH, data=data), "code reports page", StatsError
    )
    try:
        updates = partial_updates(xml_text)
        new_vs = viewstate_of_partial(xml_text, view_state)
    except PartialResponseError as exc:
        raise StatsError(str(exc)) from exc
    return updates.get(CODE_TABLE, ""), new_vs


def fetch_code_reports(client: httpx.Client) -> list[CodeReportRow]:
    """All code-test reports (list paginates one row per page)."""
    html, view_state = _page_form(client)
    rows = parse_code_rows(html)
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
        rows.extend(new_rows)
        index += len(page_rows)
    return rows


def fetch_code_summary(client: httpx.Client, row_index: int) -> CodeSummary:
    """Structured summary for one code test."""
    _html, view_state = _page_form(client)
    if row_index > 0:
        # View buttons exist only on the rendered page: paginate there.
        _fragment, view_state = _fetch_page(client, view_state, row_index)
    data = {
        CODE_VIEW_BUTTON: CODE_VIEW_BUTTON,
        CODE_FORM_MARKER: "1",
        "jakarta.faces.ViewState": view_state,
    }
    summary_html = check_response(
        client.post(CODE_PATH, data=data), "code report summary", StatsError
    )
    summary = parse_code_summary(summary_html)
    if summary is None:
        raise StatsError("code report summary not found in response")
    return summary
