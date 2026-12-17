"""Team Medals fetch: initial GET + read-only Ajax page/filter posts."""

from __future__ import annotations

import httpx

from ..datatable import page_payload, post_page
from ..session import find_form_with_field, form_view_state
from .models import MedalsResult
from .parse import (
    FORM_MARKER,
    REPUTE_PATH,
    TABLE_ID,
    find_filter_field,
    parse_student_rows,
    parse_summary,
    row_count_of,
    rows_per_page_of,
)


class MedalsError(RuntimeError):
    pass


def _view_state(html: str) -> str:
    form = find_form_with_field(html, "jakarta.faces.ViewState")
    if form is None:
        raise MedalsError("reputation page has no form with ViewState")
    return form_view_state(form, MedalsError)


def _student_page(
    client: httpx.Client,
    url: str,
    view_state: str,
    filter_id: str,
    first: int,
    rows: int,
) -> tuple[list, str]:
    """One read-only page request; returns (parsed rows, latest ViewState)."""
    data = page_payload(
        TABLE_ID,
        view_state=view_state,
        form_marker=FORM_MARKER,
        first=first,
        rows=rows,
        table_value=True,
        encode_feature=True,
        extra={filter_id: ""},
    )
    fragment, new_view_state = post_page(
        client, url, data,
        table_id=TABLE_ID, error=MedalsError, what="medals student page",
    )
    return parse_student_rows(fragment), new_view_state


def _fetch_students(
    client: httpx.Client,
    url: str,
    view_state: str,
    filter_id: str,
    *,
    first: int,
    rows: int,
    total: int,
) -> list:
    entries: list = []
    offset = first
    while offset < total:
        page_rows, view_state = _student_page(
            client, url, view_state, filter_id, first=offset, rows=rows
        )
        if not page_rows or len(page_rows) < rows:
            entries.extend(page_rows)
            break
        entries.extend(page_rows)
        offset += len(page_rows)
    return entries


def fetch_medals(
    client: httpx.Client,
    *,
    filter_text: str | None = None,
    students: bool = False,
    page: int | None = None,
    rows: int = 50,
) -> MedalsResult:
    """Fetch Team Medals. Read-only.

    ``filter_text`` triggers a filtered single-page scan (first-name
    substring; the server ignores first/rows while filtering).
    With ``students`` the student medal table is fetched: ``page``
    (with ``rows``) selects one page, otherwise all matching
    students are fetched.
    """
    html = client.get(REPUTE_PATH).text
    result = parse_summary(html)
    view_state = _view_state(html)
    filter_id = find_filter_field(html)

    if filter_text is not None:
        data = page_payload(
            TABLE_ID,
            view_state=view_state,
            form_marker=FORM_MARKER,
            table_value=True,
            encode_feature=True,
            extra={filter_id: filter_text, "rptbl_filtering": "true"},
        )
        fragment, _ = post_page(
            client, REPUTE_PATH, data,
            table_id=TABLE_ID, error=MedalsError, what="medals filter",
        )
        result.students = parse_student_rows(fragment)
        result.filter_text = filter_text
        return result

    if not students:
        return result

    page_size = rows_per_page_of(html)
    if rows is not None and rows != page_size:
        raise MedalsError(
            f"rows must be {page_size} for the medals table (got {rows})"
        )
    total = row_count_of(html)
    if page is not None:
        first, last = page * page_size, (page + 1) * page_size
        if first >= last:
            result.students = []
            return result
        result.students, _ = _student_page(
            client, REPUTE_PATH, view_state, filter_id,
            first=first, rows=last - first,
        )
        return result

    result.students = _fetch_students(
        client, REPUTE_PATH, view_state, filter_id,
        first=0, rows=page_size, total=total,
    )
    return result
