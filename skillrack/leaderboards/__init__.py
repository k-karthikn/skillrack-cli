"""Read-only leaderboards: fetch a board and format it for the terminal."""

from .board import fetch_board
from .format import BoardResult, LeaderEntry, format_board
from .parse import parse_rows
from .registry import LeaderboardError

__all__ = [
    "BoardResult",
    "LeaderEntry",
    "LeaderboardError",
    "fetch_board",
    "format_board",
    "parse_rows",
]
