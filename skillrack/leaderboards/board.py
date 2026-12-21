"""Leaderboard lists (code/MCQ/daily) -- read-only paged scans (docs/05).

Scheduling/joining tests is out of scope (AGENTS.md rule 7).
"""

from __future__ import annotations

import httpx

from ..datatable import page_payload, post_page
from ..httputil import check_response
from ..session import find_form_with_field, form_view_state
from .format import BoardResult, LeaderEntry, format_board
from .parse import note_from_html, parse_rows
from .recent import activate_recent
from .registry import FORM_MARKER, LeaderboardError, board_config

# The datatable's configured page size; any other _rows value makes the
# server answer with an empty update + viewexpire redirect (live-verified).
BOARD_ROWS = 100
MAX_BOARD_PAGES = 200


def _fetch_page(
    client: httpx.Client,
    url: str,
    first_html: str,
    view_state: str,
    first: int,
    rows_per_page: int,
    table_id: str,
    daily: bool,
) -> tuple[list[LeaderEntry], str]:
    if first == 0:
        # Initial GET renders page 0; slice if a smaller page was asked.
        return parse_rows(first_html, daily=daily)[:rows_per_page], view_state
    data = page_payload(
        table_id,
        view_state=view_state,
        form_marker=FORM_MARKER,
        first=first,
        rows=rows_per_page,
        table_value=True,
        encode_feature=True,
    )
    fragment, new_vs = post_page(
        client, url, data,
        table_id=table_id, error=LeaderboardError, what="leaderboard page",
    )
    return parse_rows(fragment, daily=daily), new_vs


def _fetch_all_pages(
    client: httpx.Client,
    url: str,
    first_html: str,
    view_state: str,
    rows_per_page: int,
    table_id: str,
    daily: bool,
) -> tuple[list[LeaderEntry], int]:
    entries: list[LeaderEntry] = []
    seen: set[tuple[str, str, str, int]] = set()
    pages = 0
    first = 0
    while pages < MAX_BOARD_PAGES:
        page_entries, view_state = _fetch_page(
            client, url, first_html, view_state,
            first, rows_per_page, table_id, daily,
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
        # A short page is the last one (exact multiples need one
        # extra fetch to confirm).
        if len(page_entries) < rows_per_page:
            break
    return entries, pages


def fetch_board(
    client: httpx.Client,
    board: str,
    *,
    page: int | None = None,
    rows_per_page: int = 100,
    ranking: str = "all",
) -> BoardResult:
    """One board: first page by default, a 0-based page, or all pages.

    ``page=None`` fetches every page (stops on an empty update);
    ``page=N`` fetches just page N in one Ajax post. ``ranking='recent'``
    selects the daily Past 7*24 Hours tab (daily boards only).
    """
    spec = board_config(board, ranking)
    url, daily = spec.url, spec.daily
    if rows_per_page != BOARD_ROWS:
        raise LeaderboardError(
            f"rows must be {BOARD_ROWS} for board {board!r} (got {rows_per_page})"
        )
    first_html = check_response(
        client.get(url), f"leaderboard {board}", LeaderboardError
    )
    form = find_form_with_field(first_html, "jakarta.faces.ViewState")
    if form is None:
        raise LeaderboardError("leaderboard form not found")
    view_state = form_view_state(form, LeaderboardError)
    result = BoardResult(
        board=board, note=note_from_html(first_html), ranking=ranking
    )
    table_id = spec.table_id
    if ranking == "recent":
        tab = spec.recent
        if tab is None:
            raise LeaderboardError(
                f"ranking 'recent' is only supported for daily boards "
                f"(got {board!r})"
            )
        first_html, view_state = activate_recent(client, url, tab, view_state)
        table_id = tab.table_id
    if page is not None:
        result.entries, _ = _fetch_page(
            client, url, first_html, view_state,
            page * rows_per_page, rows_per_page, table_id, daily,
        )
        result.pages_fetched = 1
        return result
    result.entries, result.pages_fetched = _fetch_all_pages(
        client, url, first_html, view_state,
        rows_per_page, table_id, daily,
    )
    return result


__all__ = [
    "BoardResult",
    "LeaderEntry",
    "LeaderboardError",
    "fetch_board",
    "format_board",
    "parse_rows",
]
