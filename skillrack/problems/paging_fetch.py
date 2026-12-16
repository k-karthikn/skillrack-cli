"""Single datagrid page fetches (PrimeFaces paginator Ajax posts)."""

from __future__ import annotations

import re

import httpx

from ..datatable import page_payload, post_page
from ..session import find_form_with_field, form_view_state
from .models import CODE_PROGRAM_PATH, Problem, ProblemsError
from .parsers_lists import parse_problems

PAGINATOR_RE = re.compile(r"rows:(\d+),rowCount:(\d+)")


def paginator_info(html: str) -> tuple[int, int] | None:
    """(rows_per_page, total_rows) from the paginator script config."""
    match = PAGINATOR_RE.search(html)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def datagrid_id(items: list[Problem]) -> str:
    if not items:
        raise ProblemsError("cannot paginate an empty problem list")
    return items[0].button_id.split(":")[0]


def page_view_state(html: str, items: list[Problem]) -> str:
    form = find_form_with_field(html, items[0].button_id) if items else None
    if form is None:
        raise ProblemsError("problem list form not found")
    return form_view_state(form, ProblemsError)


def fetch_problem_page(
    client: httpx.Client, view_state: str, grid_id: str, first: int, rows: int
) -> tuple[list[Problem], str]:
    """One datagrid page via the verified paginator Ajax payload."""
    data = page_payload(
        grid_id,
        view_state=view_state,
        form_marker="pcform_SUBMIT",
        first=first,
        rows=rows,
    )
    fragment, new_view_state = post_page(
        client, CODE_PROGRAM_PATH, data,
        table_id=grid_id, error=ProblemsError,
        what=f"problem page first={first}",
    )
    return parse_problems(fragment), new_view_state
