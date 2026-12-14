"""Leaderboard lists (code test + MCQ) -- read-only, paged Ajax scans.

Both boards share one datatable contract (``statustbl`` in form
``status``, 100 rows/page, rank = first + row index + 1); see
docs/05-profile-stats.md for the mapped payload. Scheduling/joining
tests themselves is out of scope (AGENTS.md rule 7) -- this module
only reads the published boards.
"""

from __future__ import annotations

import re
import httpx

from .leaderboards_format import BoardResult, LeaderEntry, format_board
from .problems.nav import check_response
from .session import find_form_with_field, html_to_text

BOARDS = {
    "code": "/faces/candidate/leaderboardtest.xhtml?RT=codetest",
    "mcq": "/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE",
}

_ROW_RE = re.compile(r'<tr[^>]*data-ri="(\d+)"[^>]*>(.*?)</tr>', re.S)
_NOTE_RE = re.compile(r"(Last updated on:[^\n]+|Update Frequency:[^\n]+)")


class LeaderboardError(RuntimeError):
    pass


def _cells(row_html: str) -> list[str]:
    return [
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cell)).strip()
        for cell in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S)
    ]


def parse_rows(html: str, first: int) -> list[LeaderEntry]:
    """Entries from one board page fragment/full page (rank = first+ri+1)."""
    entries: list[LeaderEntry] = []
    for ri, row_html in _ROW_RE.findall(html):
        cells = _cells(row_html)
        if len(cells) < 4:
            continue
        try:
            score = int(cells[3].replace(",", ""))
        except ValueError:
            continue
        entries.append(
            LeaderEntry(
                rank=first + int(ri) + 1,
                name=cells[0],
                branch=cells[1],
                registration=cells[2],
                score=score,
            )
        )
    return entries


def _note(html: str) -> str | None:
    match = _NOTE_RE.search(html_to_text(html))
    return match.group(1).strip() if match else None


def _page_url(board: str) -> str:
    try:
        return BOARDS[board]
    except KeyError:
        raise LeaderboardError(
            f"unknown board {board!r} (expected one of {sorted(BOARDS)})"
        ) from None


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
    first_html = check_response(client.get(url), f"leaderboard {board}")
    form = find_form_with_field(first_html, "jakarta.faces.ViewState")
    if form is None:
        raise LeaderboardError("leaderboard form not found")
    view_state = dict(form.fields)["jakarta.faces.ViewState"]
    note = _note(first_html)

    def fetch_page(first: int) -> tuple[list[LeaderEntry], str]:
        if first == 0 and page is None:
            return parse_rows(first_html, 0), view_state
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
        xml_text = check_response(client.post(url, data=data), "leaderboard page")
        from .partial import partial_updates, viewstate_of_partial

        updates = partial_updates(xml_text)
        new_vs = viewstate_of_partial(xml_text, view_state)
        return parse_rows(updates.get("statustbl", ""), first), new_vs

    result = BoardResult(board=board, note=note)
    if page is not None:
        entries, _ = fetch_page(page * rows_per_page)
        result.entries = entries
        result.pages_fetched = 1
        return result

    first = 0
    while True:
        entries, view_state = fetch_page(first)
        if not entries:
            break
        result.entries.extend(entries)
        result.pages_fetched += 1
        first += rows_per_page
        # A short page is the last one; an exact multiple needs one
        # extra empty fetch to confirm (handled by the loop guard).
        if len(entries) < rows_per_page:
            break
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
