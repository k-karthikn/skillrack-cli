"""Student medal table paging (rptbl read-only Ajax posts)."""

from __future__ import annotations

import re

import httpx

from ..datatable import page_payload, post_page
from .models import MedalsError, StudentMedal
from .parse import FORM_MARKER, TABLE_ID, parse_student_rows

_ROWCOUNT_RE = re.compile(r"rowCount:(\d+)")
_RPTBL_CONFIG_RE = re.compile(r'id="rptbl_s"[^>]*>(.*?)</script>', re.DOTALL)


def _rptbl_config(html: str) -> str:
    """The rptbl DataTable widget config (whole page if the script is absent).

    The reputation page renders several datatables; each carries its own
    ``rows``/``rowCount`` in its widget script, so the medals table values
    must be read from its own config, not the first match on the page.
    """
    match = _RPTBL_CONFIG_RE.search(html)
    return match.group(1) if match else html


def row_count_of(html: str) -> int:
    """Total row count from the rptbl paginator config, else 0."""
    match = _ROWCOUNT_RE.search(_rptbl_config(html))
    return int(match.group(1)) if match else 0


def rows_per_page_of(html: str) -> int:
    """Rows per page from the rptbl paginator config, else 50."""
    match = re.search(r"rows:(\d+)", _rptbl_config(html))
    return int(match.group(1)) if match else 50


def student_page(
    client: httpx.Client,
    url: str,
    view_state: str,
    filter_id: str,
    first: int,
    rows: int,
) -> tuple[list[StudentMedal], str]:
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


def fetch_students(
    client: httpx.Client,
    url: str,
    view_state: str,
    filter_id: str,
    *,
    first: int,
    rows: int,
    total: int,
) -> list[StudentMedal]:
    """Every student row from ``first`` until the table runs out."""
    entries: list[StudentMedal] = []
    offset = first
    while offset < total:
        page_rows, view_state = student_page(
            client, url, view_state, filter_id, first=offset, rows=rows
        )
        entries.extend(page_rows)
        if not page_rows or len(page_rows) < rows:
            break
        offset += len(page_rows)
    return entries
