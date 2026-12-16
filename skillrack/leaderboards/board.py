"""Leaderboard lists (code/MCQ) -- read-only paged scans (docs/05).

Scheduling/joining tests is out of scope (AGENTS.md rule 7).
"""

from __future__ import annotations

import httpx

from ..datatable import page_payload, post_page
from ..httputil import check_response
from ..session import find_form_with_field, form_view_state
from .format import BoardResult, LeaderEntry, format_board
from .parse import note_from_html, parse_rows

BOARDS = {
    "code": "/faces/candidate/leaderboardtest.xhtml?RT=codetest",
    "mcq": "/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE",
}

# JSF component ids (live-verified; docs/05).
TABLE_ID = "statustbl"
FORM_MARKER = "status_SUBMIT"

MAX_BOARD_PAGES = 200


class LeaderboardError(RuntimeError):
    pass


def _page_url(board: str) -> str:
    try:
        return BOARDS[board]
    except KeyError:
        raise LeaderboardError(
            f"unknown board {board!r} (expected one of {sorted(BOARDS)})"
        ) from None


def _fetch_page(
    client: httpx.Client,
    url: str,
    first_html: str,
    view_state: str,
    first: int,
    rows_per_page: int,
) -> tuple[list[LeaderEntry], str]:
    if first == 0:
        # Initial GET already renders page 0 (100 rows); slice if the
        # caller asked for a smaller page size.
        return parse_rows(first_html, 0)[:rows_per_page], view_state
    data = page_payload(
        TABLE_ID,
        view_state=view_state,
        form_marker=FORM_MARKER,
        first=first,
        rows=rows_per_page,
        table_value=True,
        encode_feature=True,
    )
    fragment, new_vs = post_page(
        client, url, data,
        table_id=TABLE_ID, error=LeaderboardError, what="leaderboard page",
    )
    return parse_rows(fragment, first), new_vs


def _fetch_all_pages(
    client: httpx.Client,
    url: str,
    first_html: str,
    view_state: str,
    rows_per_page: int,
) -> tuple[list[LeaderEntry], int]:
    entries: list[LeaderEntry] = []
    seen: set[tuple[str, str, str, int]] = set()
    pages = 0
    first = 0
    while pages < MAX_BOARD_PAGES:
        page_entries, view_state = _fetch_page(
            client, url, first_html, view_state, first, rows_per_page
        )
        if not page_entries:
            break
        new_entries = []
        for entry in page_entries:
            key = (entry.name, entry.branch, entry.registration, entry.score)
            if key not in seen:
                seen.add(key)
                new_entries.append(entry)
        if not new_entries:
            break
        pages += 1
        entries.extend(new_entries)
        first += rows_per_page
        # A short page is the last one; an exact multiple needs one
        # extra empty fetch to confirm (handled by the loop guard).
        if len(page_entries) < rows_per_page:
            break
    return entries, pages


def fetch_board(
    client: httpx.Client,
    board: str,
    *,
    page: int | None = None,
    rows_per_page: int = 100,
) -> BoardResult:
    """One board: first page by default, a 0-based page, or all pages.

    ``page=None`` fetches every page (stops on an empty update);
    ``page=N`` fetches just page N in one Ajax post.
    """
    url = _page_url(board)
    first_html = check_response(
        client.get(url), f"leaderboard {board}", LeaderboardError
    )
    form = find_form_with_field(first_html, "jakarta.faces.ViewState")
    if form is None:
        raise LeaderboardError("leaderboard form not found")
    view_state = form_view_state(form, LeaderboardError)
    result = BoardResult(board=board, note=note_from_html(first_html))
    if page is not None:
        result.entries, _ = _fetch_page(
            client, url, first_html, view_state, page * rows_per_page, rows_per_page
        )
        result.pages_fetched = 1
        return result
    result.entries, result.pages_fetched = _fetch_all_pages(
        client, url, first_html, view_state, rows_per_page
    )
    return result


__all__ = [
    "BOARDS",
    "BoardResult",
    "LeaderEntry",
    "LeaderboardError",
    "fetch_board",
    "format_board",
    "parse_rows",
]
