"""Leaderboard row parsing (pure HTML helpers)."""

from __future__ import annotations

import re

from ..htmltext import cells_of, html_to_text
from ..htmlutil import iter_nodes, parse_html
from .format import LeaderEntry

_NOTE_RE = re.compile(r"(Last updated on:[^\n]+|Update Frequency:[^\n]+)")


def parse_rows(html: str, first: int) -> list[LeaderEntry]:
    """Entries from one board page fragment/full page (rank = first+ri+1)."""
    entries: list[LeaderEntry] = []
    for node in iter_nodes(parse_html(html)):
        if node.tag != "tr" or "data-ri" not in node.attrs:
            continue
        cells = cells_of(node)
        if len(cells) < 4:
            continue
        try:
            rank = first + int(node.attrs["data-ri"]) + 1
            score = int(cells[3].replace(",", ""))
        except ValueError:
            continue
        entries.append(
            LeaderEntry(
                rank=rank,
                name=cells[0],
                branch=cells[1],
                registration=cells[2],
                score=score,
            )
        )
    return entries


def note_from_html(html: str) -> str | None:
    match = _NOTE_RE.search(html_to_text(html))
    return match.group(1).strip() if match else None
