"""Team Medals fetch: initial GET + read-only Ajax page/filter posts."""

from __future__ import annotations

import httpx

from ..datatable import page_payload, post_page
from ..httputil import check_response
from ..session import find_form_with_field, form_view_state
from .models import MedalsError, MedalsResult
from .parse import (
    FORM_MARKER,
    REPUTE_PATH,
    TABLE_ID,
    find_filter_field,
    parse_student_rows,
    parse_summary,
)
from .students import fetch_students, row_count_of, rows_per_page_of, student_page


def _view_state(html: str) -> str:
    form = find_form_with_field(html, "jakarta.faces.ViewState")
    if form is None:
        raise MedalsError("reputation page has no form with ViewState")
    return form_view_state(form, MedalsError)


def _filter_students(
    client: httpx.Client,
    view_state: str,
    filter_id: str,
    filter_text: str,
    result: MedalsResult,
) -> MedalsResult:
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


def _students_page(
    client: httpx.Client,
    view_state: str,
    filter_id: str,
    page: int,
    page_size: int,
    result: MedalsResult,
) -> MedalsResult:
    first, last = page * page_size, (page + 1) * page_size
    if first >= last:
        result.students = []
        return result
    result.students, _ = student_page(
        client, REPUTE_PATH, view_state, filter_id,
        first=first, rows=last - first,
    )
    return result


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
    html = check_response(client.get(REPUTE_PATH), "reputation", MedalsError)
    result = parse_summary(html)
    view_state = _view_state(html)
    filter_id = find_filter_field(html)

    if filter_text is not None:
        return _filter_students(client, view_state, filter_id, filter_text, result)
    if not students:
        return result

    page_size = rows_per_page_of(html)
    if rows != page_size:
        raise MedalsError(
            f"rows must be {page_size} for the medals table (got {rows})"
        )
    if page is not None:
        return _students_page(client, view_state, filter_id, page, page_size, result)
    total = row_count_of(html)
    result.students = fetch_students(
        client, REPUTE_PATH, view_state, filter_id,
        first=0, rows=page_size, total=total,
    )
    return result
