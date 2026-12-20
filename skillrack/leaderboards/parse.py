"""Leaderboard row parsing (pure HTML helpers)."""

from __future__ import annotations

import re

from ..htmltext import cells_of, html_to_text
from ..htmlutil import iter_nodes, parse_html
from .format import LeaderEntry

_NOTE_RE = re.compile(r"(Last updated on:[^\n]+|Update Frequency:[^\n]+)")


def parse_rows(html: str, *, daily: bool = False) -> list[LeaderEntry]:
    """Entries from one board page fragment/full page (rank = data-ri + 1).

    ``data-ri`` is the global row index (it continues across Ajax pages,
    live-verified on the code, daily and medals datatables), so no page
    offset is added. ``daily`` selects the daily-challenge board row
    shape: [profile pic, name, solved count, college, branch].
    """
    entries: list[LeaderEntry] = []
    for node in iter_nodes(parse_html(html)):
        if node.tag != "tr" or "data-ri" not in node.attrs:
            continue
        cells = cells_of(node)
        if daily:
            if len(cells) < 5:
                continue
            # Daily rows: [pic, name, count, college, branch]; the
            # college fills the registration slot (shared entry shape).
            name = cells[1]
            score_text = cells[2]
            registration = cells[3]
            branch = cells[4]
        else:
            if len(cells) < 4:
                continue
            name = cells[0]
            branch = cells[1]
            registration = cells[2]
            score_text = cells[3]
        try:
            rank = int(node.attrs["data-ri"]) + 1
            score = int(score_text.replace(",", ""))
        except ValueError:
            continue
        entries.append(
            LeaderEntry(
                rank=rank,
                name=name,
                branch=branch,
                registration=registration,
                score=score,
            )
        )
    return entries


def note_from_html(html: str) -> str | None:
    match = _NOTE_RE.search(html_to_text(html))
    return match.group(1).strip() if match else None
