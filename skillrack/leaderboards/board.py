"""Leaderboard lists (code/MCQ) -- read-only paged scans (docs/05).

Scheduling/joining tests is out of scope (AGENTS.md rule 7).
"""

from __future__ import annotations

import httpx

from ..httputil import check_response
from ..partial import PartialResponseError, partial_updates, viewstate_of_partial
from ..session import find_form_with_field, form_view_state
from .format import BoardResult, LeaderEntry, format_board
from .parse import note_from_html, parse_rows

BOARDS = {
    "code": "/faces/candidate/leaderboardtest.xhtml?RT=codetest",
    "mcq": "/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE",
}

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
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": "statustbl",
        "jakarta.faces.partial.execute": "statustbl",
        "jakarta.faces.partial.render": "statustbl",
        "statustbl": "statustbl",
        "statustbl_pagination": "true",
        "statustbl_skipChildren": "true",
        "statustbl_encodeFeature": "true",
        "statustbl_first": str(first),
        "statustbl_rows": str(rows_per_page),
        "status_SUBMIT": "1",
        "jakarta.faces.ViewState": view_state,
    }
    xml_text = check_response(
        client.post(url, data=data), "leaderboard page", LeaderboardError
    )
    try:
        updates = partial_updates(xml_text)
        new_vs = viewstate_of_partial(xml_text, view_state)
    except PartialResponseError as exc:
        raise LeaderboardError(str(exc)) from exc
    return parse_rows(updates.get("statustbl", ""), first), new_vs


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
