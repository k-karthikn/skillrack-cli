"""Leaderboard result types + text formatting."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LeaderEntry:
    rank: int
    name: str
    branch: str
    registration: str
    score: int


@dataclass
class BoardResult:
    board: str
    note: str | None
    entries: list[LeaderEntry] = field(default_factory=list)
    pages_fetched: int = 0
    ranking: str = "all"


def format_entry(entry: LeaderEntry, own_roll: str | None = None) -> str:
    """One leaderboard row (``<- you`` marks the caller's own entry)."""
    mine = "  <- you" if own_roll and entry.registration == own_roll else ""
    return (
        f"{entry.rank:>4}. {entry.name} ({entry.branch}, "
        f"{entry.registration}) — {entry.score}{mine}"
    )


def format_board(result: BoardResult, own_roll: str | None = None) -> str:
    lines = []
    header = f"{result.board} leaderboard"
    if result.ranking == "recent":
        header += " (Past 7*24 Hours)"
    if result.note:
        header += f" — {result.note}"
    lines.append(header)
    lines.extend(format_entry(entry, own_roll) for entry in result.entries)
    return "\n".join(lines)
